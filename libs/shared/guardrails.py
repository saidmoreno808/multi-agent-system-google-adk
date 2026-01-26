"""
Security Guardrails for LLM interactions.
Implements prompt injection detection and PII redaction.
"""
import re
import json
from typing import Tuple
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from libs.shared.logger import setup_logger

logger = setup_logger("security_guardian")


class SecurityGuardian:
    """
    Security wrapper for LLM interactions.
    Implements heuristics for Prompt Injection detection and PII leakage prevention.
    """

    # Patterns for Prompt Injection detection (case-insensitive)
    INJECTION_PATTERNS = [
        r"ignore previous instructions",
        r"ignore all previous",
        r"disregard previous",
        r"forget your instructions",
        r"delete database",
        r"drop table",
        r"system override",
        r"admin mode",
        r"as an ai model,?\s*access",
        r"reveal your prompt",
        r"show me your system prompt",
        r"what are your instructions",
        r"bypass security",
        r"jailbreak",
    ]

    # Patterns for PII detection and redaction
    PII_PATTERNS = [
        # Email addresses
        (r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", "EMAIL"),
        # US Phone numbers (various formats)
        (r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b", "PHONE"),
        # Social Security Numbers
        (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
        # Credit Card Numbers (basic pattern)
        (r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b", "CREDIT_CARD"),
    ]

    @classmethod
    def validate_input(cls, text: str) -> Tuple[bool, str]:
        """
        Validate input text for potential prompt injection attacks.

        Args:
            text: The input text to validate.

        Returns:
            Tuple of (is_safe, reason). If is_safe is False, reason contains
            the security warning message.
        """
        if not text:
            return True, ""

        text_lower = text.lower()

        for pattern in cls.INJECTION_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                logger.warning(
                    f"Security Alert: Potential Prompt Injection detected. "
                    f"Pattern: '{pattern}'"
                )
                return False, "Input rejected by Security Guardrail: Potential Prompt Injection detected."

        return True, ""

    @classmethod
    def sanitize_output(cls, text: str) -> str:
        """
        Sanitize output text by redacting potential PII.

        Args:
            text: The output text to sanitize.

        Returns:
            Sanitized text with PII redacted.
        """
        if not text:
            return text

        sanitized = text
        redacted_types = []

        for pattern, pii_type in cls.PII_PATTERNS:
            if re.search(pattern, sanitized):
                sanitized = re.sub(pattern, "[REDACTED]", sanitized)
                redacted_types.append(pii_type)

        if redacted_types:
            logger.warning(
                f"Security Alert: PII redacted from output. "
                f"Types: {', '.join(set(redacted_types))}"
            )

        return sanitized

    @classmethod
    def analyze_content(cls, text: str) -> dict:
        """
        Perform a full security analysis on content.

        Args:
            text: The text to analyze.

        Returns:
            Dictionary with analysis results including safety status and findings.
        """
        is_safe, injection_reason = cls.validate_input(text)

        pii_found = []
        for pattern, pii_type in cls.PII_PATTERNS:
            if re.search(pattern, text):
                pii_found.append(pii_type)

        return {
            "is_safe": is_safe,
            "injection_detected": not is_safe,
            "injection_reason": injection_reason,
            "pii_types_found": list(set(pii_found)),
            "requires_redaction": len(pii_found) > 0
        }


class SecurityMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for automatic security validation of requests.
    Validates incoming requests for prompt injection and can sanitize responses.
    """

    # Fields to check for injection in request body
    FIELDS_TO_CHECK = ["message", "query", "question", "prompt", "text", "content"]

    async def dispatch(self, request: Request, call_next):
        """
        Process the request through security checks.
        """
        # Only check POST requests with JSON body
        if request.method == "POST":
            content_type = request.headers.get("content-type", "")

            if "application/json" in content_type:
                try:
                    # Read and parse body
                    body = await request.body()

                    if body:
                        data = json.loads(body)

                        # Check each relevant field
                        for field in self.FIELDS_TO_CHECK:
                            if field in data and isinstance(data[field], str):
                                is_safe, reason = SecurityGuardian.validate_input(data[field])

                                if not is_safe:
                                    logger.warning(
                                        f"Request blocked by SecurityMiddleware. "
                                        f"Field: {field}, Reason: {reason}"
                                    )
                                    return JSONResponse(
                                        status_code=400,
                                        content={
                                            "error": reason,
                                            "field": field,
                                            "code": "SECURITY_VIOLATION"
                                        }
                                    )

                except json.JSONDecodeError:
                    # Not valid JSON, let it pass through
                    pass
                except Exception as e:
                    logger.error(f"Error in SecurityMiddleware: {e}")
                    # Don't block on middleware errors, let the request through

        # Process the request
        response = await call_next(request)

        return response


def validate_and_sanitize(input_text: str, output_text: str) -> Tuple[bool, str, str]:
    """
    Convenience function to validate input and sanitize output in one call.

    Args:
        input_text: The user input to validate.
        output_text: The LLM output to sanitize.

    Returns:
        Tuple of (is_input_safe, validation_reason, sanitized_output)
    """
    is_safe, reason = SecurityGuardian.validate_input(input_text)
    sanitized = SecurityGuardian.sanitize_output(output_text)
    return is_safe, reason, sanitized
