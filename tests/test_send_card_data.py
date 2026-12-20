import unittest
from unittest.mock import patch, MagicMock
import serial
import logging
import io

from license.exceptions import SerialConnectionError, SerialReadError, LicenseParserError


class TestSendCardData(unittest.TestCase):
    
    def setUp(self):
        # Set up logging to capture log records for testing
        self.logger = logging.getLogger('license.send_card_data')
        self.handler = logging.StreamHandler()
        self.handler.setLevel(logging.ERROR)
        self.logger.addHandler(self.handler)
        self.logger.setLevel(logging.ERROR)

    @patch('license.send_card_data.serial.serial_for_url')
    def test_open_rs232_serial_exception(self, mock_serial_for_url):
        """Test that SerialException on open raises SerialConnectionError with __cause__ set"""
        mock_serial_for_url.side_effect = serial.SerialException("Connection failed")
        
        # Import here to avoid circular import issues
        from license.send_card_data import open_rs232
        
        with self.assertRaises(SerialConnectionError) as context:
            open_rs232()
            
        self.assertIsNotNone(context.exception.__cause__)
        self.assertIsInstance(context.exception.__cause__, serial.SerialException)

    @patch('license.send_card_data.serial.serial_for_url')
    def test_open_rs232_os_error(self, mock_serial_for_url):
        """Test that OSError/TimeoutError on open raises SerialConnectionError"""
        mock_serial_for_url.side_effect = OSError("Connection refused")
        
        # Import here to avoid circular import issues
        from license.send_card_data import open_rs232
        
        with self.assertRaises(SerialConnectionError) as context:
            open_rs232()
            
        self.assertIsNotNone(context.exception.__cause__)
        self.assertIsInstance(context.exception.__cause__, OSError)

    @patch('license.send_card_data.serial.serial_for_url')
    def test_open_rs232_baud_rate_fallback(self, mock_serial_for_url):
        """Test that baud-rate ValueError triggers fallback and returns the port"""
        # Import here to avoid circular import issues
        from license.send_card_data import open_rs232
        
        # First call raises ValueError with baud rate rejection
        mock_serial_for_url.side_effect = [
            ValueError("remote rejected value for option 'baud rate'"),
            MagicMock()  # Second call succeeds
        ]
        
        result = open_rs232()
        self.assertIsNotNone(result)
        # Should have been called twice
        self.assertEqual(mock_serial_for_url.call_count, 2)

    @patch('license.send_card_data.serial.serial_for_url')
    def test_open_rs232_other_value_error(self, mock_serial_for_url):
        """Test that other ValueError raises SerialConnectionError"""
        # Import here to avoid circular import issues
        from license.send_card_data import open_rs232
        
        mock_serial_for_url.side_effect = ValueError("Some other error")
        
        with self.assertRaises(SerialConnectionError) as context:
            open_rs232()
            
        self.assertIsNotNone(context.exception.__cause__)
        self.assertIsInstance(context.exception.__cause__, ValueError)

    @patch('license.send_card_data.serial.serial_for_url')
    def test_open_rs232_fallback_serial_exception(self, mock_serial_for_url):
        """Test that fallback also failing with SerialException raises SerialConnectionError"""
        # Import here to avoid circular import issues
        from license.send_card_data import open_rs232
        
        # First call raises ValueError with baud rate rejection
        # Second call raises SerialException
        mock_serial_for_url.side_effect = [
            ValueError("remote rejected value for option 'baud rate'"),
            serial.SerialException("Fallback failed")
        ]
        
        with self.assertRaises(SerialConnectionError) as context:
            open_rs232()
            
        self.assertIsNotNone(context.exception.__cause__)
        self.assertIsInstance(context.exception.__cause__, serial.SerialException)

    @patch('license.send_card_data.open_rs232')
    def test_main_serial_exception(self, mock_open_rs232):
        """Test main() with a mock port whose read raises SerialException -> raises SerialReadError with __cause__ set AND ser.close() is called"""
        # Create a mock serial port
        mock_ser = MagicMock()
        mock_ser.read.side_effect = serial.SerialException("Read failed")
        mock_open_rs232.return_value = mock_ser
        
        # Import here to avoid circular import issues
        from license.send_card_data import main
        
        with self.assertRaises(SerialReadError) as context:
            main()
            
        # Check that the exception has __cause__ set
        self.assertIsNotNone(context.exception.__cause__)
        self.assertIsInstance(context.exception.__cause__, serial.SerialException)
        
        # Check that ser.close() was called
        mock_ser.close.assert_called_once()

    @patch('license.send_card_data.open_rs232')
    def test_main_empty_read_then_keyboard_interrupt(self, mock_open_rs232):
        """Test main() with a mock port whose read returns b'' (empty read / timeout) and then raises KeyboardInterrupt -> main() returns 0 cleanly AND ser.close() is called"""
        # Create a mock serial port
        mock_ser = MagicMock()
        # First read returns empty bytes, then raise KeyboardInterrupt
        mock_ser.read.side_effect = [b'', KeyboardInterrupt()]
        mock_open_rs232.return_value = mock_ser
        
        # Import here to avoid circular import issues
        from license.send_card_data import main
        
        # This should return 0 cleanly without raising an exception
        result = main()
        self.assertEqual(result, 0)
        
        # Check that ser.close() was called
        mock_ser.close.assert_called_once()

    def test_main_log_record_no_raw_payload(self):
        """Test log record emitted on failure and verify NOT to contain raw card payload bytes"""
        # Create a mock serial port that raises SerialException with a specific payload
        with patch('license.send_card_data.open_rs232') as mock_open_rs232:
            mock_ser = MagicMock()
            mock_ser.read.side_effect = [b"SENSITIVE_CARD_PAYLOAD_12345", serial.SerialException("Read failed")]
            mock_open_rs232.return_value = mock_ser
            
            # Capture logs
            log_stream = io.StringIO()
            handler = logging.StreamHandler(log_stream)
            logger = logging.getLogger('license.send_card_data')
            logger.addHandler(handler)
            logger.setLevel(logging.ERROR)
            
            # Import here to avoid circular import issues
            from license.send_card_data import main
            
            with self.assertRaises(SerialReadError):
                main()
                
            # Check that the log doesn't contain raw bytes (by checking string representation)
            log_contents = log_stream.getvalue()
            # The log should not contain any binary data or raw card payloads
            self.assertIn("Serial communication error during read", log_contents)
            
            # Verify no hex or binary characters that would indicate raw payload in logs
            # Check for the specific sensitive payload - it should NOT be in logs
            self.assertNotIn("SENSITIVE_CARD_PAYLOAD_12345", log_contents)
            self.assertNotIn("\\x00", log_contents)  # Should not contain null bytes
            self.assertNotIn("\\xff", log_contents)  # Should not contain 0xFF bytes
            
            logger.removeHandler(handler)

    def tearDown(self):
        self.logger.removeHandler(self.handler)


if __name__ == '__main__':
    unittest.main()