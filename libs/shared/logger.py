import logging
import json
import time
from datetime import datetime
import uuid
from contextvars import ContextVar

# Context variable to store correlation ID across async tasks
correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="")

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "correlation_id": correlation_id_ctx.get(),
            "component": getattr(record, "component", "unknown"),
        }
        if record.exc_info:
            log_record["stack_trace"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

def setup_logger(name: str, level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    
    return logger

def set_correlation_id(cid: str = None):
    if not cid:
        cid = str(uuid.uuid4())
    correlation_id_ctx.set(cid)
    return cid

def get_correlation_id():
    return correlation_id_ctx.get()
