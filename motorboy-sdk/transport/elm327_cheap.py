import serial, time
class CheapELM327:
    def __init__(self, port="/dev/rfcomm0"):
        self.port = port
        self.ser = None
    def connect(self):
        # ลองแค่ 1 ครั้ง ถ้าไม่ได้ให้หยุด ไม่วน
        try:
            self.ser = serial.Serial(self.port, 38400, timeout=0.5)
            self.ser.write(b"ATZ\r"); time.sleep(0.8)
            print("ต่อ ELM327 ได้แล้ว")
            return True
        except Exception as e:
            print(f"ต่อไม่ได้: {e}")
            print("เช็คว่า Pair OBDII แล้วหรือยัง + rfcomm bind แล้วหรือยัง")
            return False
    def send_raw(self, cmd):
        if not self.ser:
            print("ยังไม่ได้ต่อ ELM327")
            return None
        self.ser.reset_input_buffer()
        self.ser.write((cmd+"\r").encode())
        time.sleep(0.1)
        return self.ser.read_all().decode(errors='ignore')
