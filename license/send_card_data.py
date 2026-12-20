import logging
import sys

import serial
from license.exceptions import LicenseParserError, SerialConnectionError, SerialReadError

logger = logging.getLogger(__name__)

DEFAULT_DEVICE = "rfc2217://10.1.1.6:9990"


def open_rs232(speed: int = 115200, device: str = DEFAULT_DEVICE) -> serial.Serial:
    """Open a serial connection to the card reader.
    
    Args:
        speed: Baud rate for the serial connection (default 115200)
        device: Serial device path (default rfc2217://10.1.1.6:9990)
        
    Returns:
        An open serial port object
        
    Raises:
        SerialConnectionError: If unable to open or configure the serial device
    """
    try:
        serial_port = serial.serial_for_url(device, int(speed), timeout=5)
    except ValueError as err:
        # Log and re-raise non-baud-rate ValueErrors as SerialConnectionError 
        if "remote rejected value for option 'baud rate'" not in str(err):
            logger.error("Unable to open serial device %s: %s", device, err)
            raise SerialConnectionError(f"Unable to open serial device {device}") from err
        # For baud rate rejection, retry without specifying the baud rate
        try:
            serial_port = serial.serial_for_url(device, timeout=5)
        except (serial.SerialException, OSError) as fallback_err:
            logger.error("Unable to open serial device %s: %s", device, fallback_err)
            raise SerialConnectionError(f"Unable to open serial device {device}") from fallback_err
    except (serial.SerialException, OSError) as err:
        logger.error("Unable to open serial device %s: %s", device, err)
        raise SerialConnectionError(f"Unable to open serial device {device}") from err
    
    return serial_port


def main() -> int:
    """Main function to read data from the serial card reader.
    
    Returns:
        0 on success, 1 on LicenseParserError
    """
    ser = open_rs232(9600)
    
    try:
        while True:
            try:
                data = ser.read()
                if not data:  # Empty read (timeout)
                    continue
                else:
                    print(data)
            except serial.SerialException as err:
                logger.error("Serial communication error during read: %s", err)
                raise SerialReadError("Serial communication error during read") from err
    except KeyboardInterrupt:
        # Handle KeyboardInterrupt by exiting loop cleanly
        return 0
    finally:
        try:
            ser.close()
        except serial.SerialException as err:
            logger.warning("Warning: Failed to close serial device: %s", err)
    
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        main()
    except LicenseParserError as err:
        logger.error("License parser error: %s", err)
        sys.exit(1)