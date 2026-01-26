from typing import Optional, Any, Dict
import uuid
import json
import asyncio
from google.adk.sessions import BaseSessionService, Session
from redis import Redis
from libs.shared.config import settings

import base64

class RedisSessionService(BaseSessionService):
    def __init__(self, redis_url: str = settings.REDIS_URL):
        self.redis = Redis.from_url(redis_url, decode_responses=True)

    def _serialize(self, obj: Any) -> str:
        """Custom serialization to handle bytes and complex types."""
        import base64
        import json
        from google.genai import types as genai_types

        def to_dict_recurse(o):
            # 1. Handle Bytes directly
            if isinstance(o, bytes):
                return {'__bytes__': base64.b64encode(o).decode('ascii')}
            
            # 2. Handle Google GenAI types specifically
            if hasattr(o, "inline_data") and o.inline_data:
                # Force extraction of inline data
                return {
                    "inline_data": {
                        "mime_type": o.inline_data.mime_type,
                        "data": base64.b64encode(o.inline_data.data).decode('ascii')
                    }
                }
            
            # 3. Handle Pydantic models (general)
            if hasattr(o, 'model_dump'):
                # We can't trust model_dump for nested complex types sometimes
                # So we iterate fields if possible, or fallback to dump
                try:
                    d = o.model_dump()
                    return to_dict_recurse(d)
                except:
                    pass

            # 4. Handle Lists and Dicts
            if isinstance(o, dict):
                return {k: to_dict_recurse(v) for k, v in o.items()}
            if isinstance(o, list):
                return [to_dict_recurse(v) for v in o]
            
            # 5. Handle objects with __dict__ (generic classes)
            if hasattr(o, "__dict__"):
                return to_dict_recurse(o.__dict__)

            return o

        try:
            # Manually reconstruct the session dict to ensure events are traversed
            if isinstance(obj, Session):
                data = {
                    "id": obj.id,
                    "app_name": obj.app_name,
                    "user_id": obj.user_id,
                    "events": [to_dict_recurse(e) for e in obj.events],
                    "state": to_dict_recurse(obj.state) if hasattr(obj, 'state') and obj.state else {}
                }
            else:
                data = to_dict_recurse(obj)

            json_str = json.dumps(data)
            # print(f"DEBUG: Serialized size: {len(json_str)}")
            return json_str

        except Exception as e:
            print(f"Serialization error: {e}")
            import traceback
            traceback.print_exc()
            return "{}"

    def _deserialize(self, data: str) -> dict:
        """Custom deserialization to restore bytes."""
        import json
        import base64
        
        def object_hook(dct):
            if '__bytes__' in dct:
                return base64.b64decode(dct['__bytes__'])
            return dct
            
        def restore_inline_data_recurse(o):
            if isinstance(o, dict):
                # Check for inline_data pattern
                if 'inline_data' in o and isinstance(o['inline_data'], dict):
                    blob = o['inline_data']
                    if 'data' in blob and isinstance(blob['data'], str):
                         try:
                             # Decode base64 to bytes
                             blob['data'] = base64.b64decode(blob['data'])
                         except:
                             pass
                
                return {k: restore_inline_data_recurse(v) for k, v in o.items()}
            
            if isinstance(o, list):
                return [restore_inline_data_recurse(v) for v in o]
            
            return o

        try:
            dict_data = json.loads(data, object_hook=object_hook)
            # Post-process to handle keys that object_hook missed (nested dicts)
            dict_data = restore_inline_data_recurse(dict_data)
            return dict_data
        except Exception as e:
            print(f"JSON Decode Error: {e}")
            return {}

    async def create_session(
        self,
        app_name: str,
        user_id: str,
        session_id: Optional[str] = None,
        **kwargs: Any,
    ) -> Session:
        sid = session_id or str(uuid.uuid4())
        session = Session(id=sid, app_name=app_name, user_id=user_id)
        await self.save_session(session)
        return session

    async def get_session(
        self, app_name: str, user_id: str, session_id: str
    ) -> Optional[Session]:
        key = f"session:{app_name}:{user_id}:{session_id}"
        data = self.redis.get(key)
        if data:
            try:
                dict_data = self._deserialize(data)
                return Session.model_validate(dict_data)
            except Exception as e:
                # Fallback or log error
                print(f"Error deserializing session {session_id}: {e}")
                return None
        return None

    async def save_session(self, session: Session) -> None:
        import inspect
        caller = inspect.stack()[1].function
        print(f"DEBUG: save_session called by {caller} for {session.id}. History len: {len(session.events) if hasattr(session, 'events') else 'No events'}")
        
        try:
            key = f"session:{session.app_name}:{session.user_id}:{session.id}"
            # Use custom serializer
            json_str = self._serialize(session)
            print(f"DEBUG: Serialization successful. Size: {len(json_str)} chars")
            self.redis.set(key, json_str)
            print(f"DEBUG: Redis set successful for {key}")
        except Exception as e:
            print(f"ERROR in save_session: {e}")
            import traceback
            traceback.print_exc()

    async def delete_session(
        self, app_name: str, user_id: str, session_id: str
    ) -> None:
        key = f"session:{app_name}:{user_id}:{session_id}"
        self.redis.delete(key)

    async def list_sessions(
        self, app_name: str, user_id: str
    ) -> list[Session]:
        pattern = f"session:{app_name}:{user_id}:*"
        keys = self.redis.keys(pattern)
        sessions = []
        for key in keys:
            data = self.redis.get(key)
            if data:
                try:
                    dict_data = self._deserialize(data)
                    sessions.append(Session.model_validate(dict_data))
                except Exception:
                    pass
        return sessions
