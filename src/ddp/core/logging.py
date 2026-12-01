import logging
import re
import sys

_SENSITIVE_RE = re.compile(
    r"("
    r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"  # PAN-like
    r"|"
    r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"  # Aadhaar-like
    r"|"
    r"(password|passwd|secret|api_key|token)\s*[:=]\s*\S+"
    r")",
    re.IGNORECASE,
)


class RedactingFilter(logging.Filter):
    """Strip PAN/Aadhaar-like values and credential literals from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SENSITIVE_RE.sub("[REDACTED]", record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: _SENSITIVE_RE.sub("[REDACTED]", v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    _SENSITIVE_RE.sub("[REDACTED]", a) if isinstance(a, str) else a
                    for a in record.args
                )
        return True


def setup_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    if root.handlers:
        for handler in root.handlers:
            handler.addFilter(RedactingFilter())
        root.setLevel(level.upper())
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    handler.addFilter(RedactingFilter())
    root.addHandler(handler)
    root.setLevel(level.upper())


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
