class LicenseParserError(Exception):
    """Base exception for license parser errors."""
    pass


class SerialConnectionError(LicenseParserError):
    """Raised when unable to open or configure a serial device."""
    pass


class SerialReadError(LicenseParserError):
    """Raised when there is a failure during read/write on an open serial port."""
    pass