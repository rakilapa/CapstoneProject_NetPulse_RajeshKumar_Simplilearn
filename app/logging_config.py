"""Logging configuration for NetPulse with Python logging and structlog."""

import logging
import sys
import structlog


def configure_logging():
    """Configure Python logging and structlog for structured JSON events.
    
    Sets up:
    - Python logging with INFO level
    - Named loggers for modules
    - structlog integration with JSON output
    - ISO timestamp and context variables in all events
    - Sensitive field redaction
    """
    # Configure standard Python logging
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Remove any existing handlers to prevent duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Add stream handler for Python logging
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    root_logger.addHandler(handler)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            RedactionProcessor(),
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


class RedactionProcessor:
    """Processor that masks sensitive field values in logs.
    
    Replaces values for sensitive keys (password, token, api_key, 
    authorization, secret) with "***" to prevent accidental credential leaks.
    
    This is a last-resort safety net; developers should still avoid logging
    sensitive data, request bodies, or personal information.
    """
    
    SENSITIVE_KEYS = {
        "password",
        "hashed_password",
        "token",
        "api_key",
        "authorization",
        "secret",
        "cookie",
    }
    
    def __call__(self, logger, name, event_dict):
        """Redact sensitive field values."""
        for key in list(event_dict.keys()):
            normalized_key = key.lower()
            if any(sensitive_key in normalized_key for sensitive_key in self.SENSITIVE_KEYS):
                event_dict[key] = "***"
        return event_dict
