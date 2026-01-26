from google.genai import types
from libs.shared.logger import setup_logger

logger = setup_logger("document_parser_lib")

def create_document_part(file_content: bytes, mime_type: str) -> types.Part:
    """
    Creates a Part object for Gemini Multimodal input.
    """
    logger.info(f"Creating multimodal part for {mime_type} ({len(file_content)} bytes)")
    return types.Part.from_bytes(data=file_content, mime_type=mime_type)
