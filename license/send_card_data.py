from base64 import b64decode

import serial


def open_rs232(speed=115200):
    device = "rfc2217://10.1.1.6:9990"
    try:
        serial_port = serial.serial_for_url(device, int(speed), timeout=5)
    except ValueError as err:
        if "remote rejected value for option 'baud rate'" in str(err):
            serial_port = serial.serial_for_url(device, timeout=5)
        else:
            raise
    return serial_port

def main():
    data = b64decode("")
    ser = open_rs232(9600)
    while True:
        print(ser.read())
    ser.write(data)

if __name__ == "__main__":
    main()
