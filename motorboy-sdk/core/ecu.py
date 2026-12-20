# MotorBoy ECU - API หลัก ช่างเรียกแค่ตัวนี้ตัวเดียว
import time

class MotorBoyECU:
    def __init__(self, transport):
        self.transport = transport
        self.last_req = 0
        self.cache = {}
        # Cheap-First: ตัวถูกห่าง 180ms
        self.min_interval = 0.18

    def _throttled_request(self, pid):
        # Cache 800ms กันถามซ้ำ
        if pid in self.cache:
            val, t = self.cache[pid]
            if time.time() - t < 0.8:
                return val
        # กันรัว
        wait = self.min_interval - (time.time() - self.last_req)
        if wait > 0: time.sleep(wait)
        self.last_req = time.time()
        val = self.transport.request_pid(pid)
        self.cache[pid] = (val, time.time())
        return val

    def live_data(self):
        # อ่าน 5 ค่าหลักทีละตัว ห้ามรัว
        raw_rpm = self._throttled_request("010C")
        raw_eot = self._throttled_request("0105")
        raw_map = self._throttled_request("010B")
        raw_tp = self._throttled_request("0111")
        raw_batt = self._throttled_request("0142")
        # แปลง Hex -> ตัวเลข (แบบย่อ ใส่ฟังก์ชัน parse จริงทีหลัง)
        return {"rpm": raw_rpm, "eot": raw_eot, "map": raw_map, "tp": raw_tp, "batt": raw_batt}

    def read_dtc(self):
        self.cache.clear()
        return self._throttled_request("03")

    def clear_dtc(self):
        time.sleep(0.5)
        r = self.transport.send_raw("04")
        self.cache.clear()
        time.sleep(0.5)
        return r
