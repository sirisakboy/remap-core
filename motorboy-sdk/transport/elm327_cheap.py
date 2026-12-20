# MotorBoy SDK - Cheap-First ELM327
# ฐานคือตัวถูก 150 บาท ถ้าตัวถูกรอด ตัวแพงสบาย
import serial, time

class CheapELM327:
    def __init__(self, port="/dev/rfcomm0"):
        self.port = port
        self.ser = None
        self.is_clone = True

    def connect(self):
        for baud in [38400, 9600, 115200, 500000]:
            try:
                self.ser = serial.Serial(self.port, baud, timeout=0.3)
                self.ser.write(b"ATZ\r"); time.sleep(0.5)
                self.ser.reset_input_buffer()
                resp = self.ser.read_all().decode(errors='ignore')
                if "ELM327" in resp or "OBDII" in resp:
                    print(f"เจอ ELM327 Baud {baud}")
                    break
            except: continue
        self._safe_init()
        return True

    def _safe_init(self):
        # ตัวถูกห้ามรัว ส่งทีละคำสั่งห่าง 100ms
        for cmd, wait in [("ATZ",0.8),("ATE0",0.1),("ATL0",0.1),("ATS0",0.1),("ATH0",0.1),("ATAT1",0.1),("ATST32",0.1),("ATSP0",0.1)]:
            self.send_raw(cmd); time.sleep(wait)

    def send_raw(self, cmd, retries=2):
        for i in range(retries):
            try:
                self.ser.reset_input_buffer()
                self.ser.write((cmd+"\r").encode())
                time.sleep(0.08)
                resp = self.ser.read_all().decode(errors='ignore')
                resp = resp.replace(">","").replace("SEARCHING...","").strip()
                if "NO DATA" in resp or "UNABLE" in resp:
                    time.sleep(0.2); continue
                if resp: return resp
            except:
                print("Bluetooth หลุด ต่อใหม่..."); time.sleep(1); self.connect()
        return None

    def request_pid(self, pid):
        return self.send_raw(pid)
