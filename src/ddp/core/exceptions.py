class DDPError(Exception):
    """Base application error."""


class ConfigError(DDPError):
    """Invalid or missing configuration."""


class SourceValidationError(DDPError):
    """Data source path/connection is invalid or unauthorized."""


class PathSafetyError(DDPError):
    """Path escapes configured root or violates safety rules."""


class ExtractionError(DDPError):
    """Text extraction failed for a file."""
