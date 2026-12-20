# SensorDoctor - ไม่ถอด ไม่เดา ฟันธงด้วยตัวเลข 3 ชั้น
class SensorDoctor:
    def __init__(self, ecu):
        self.ecu = ecu

    def judge_eot(self, on, idle):
        if on['eot'] < -30: return ("FAIL", "EOT ขาด -40 สายขาด/ปลั๊กหลุด เปลี่ยน 650บ")
        if on['eot'] > 150: return ("FAIL", "EOT ช็อต 200+ ช็อตลงกราวด์")
        if on['eot'] < 40 and abs(on['eot']-on['iat']) > 5:
            return ("FAIL", f"EOT เพี้ยน EOT {on['eot']}C แต่ IAT {on['iat']}C ตอนเครื่องเย็นต้องเท่ากัน")
        if idle['eot'] < 60: return ("WARN", "เครื่องยังไม่ร้อน รออีก 3 นาที")
        return ("PASS", f"EOT ปกติ {idle['eot']}C ไม่ต้องเปลี่ยน")

    def judge_tp(self, on, snap):
        if on['tp'] > 5: return ("FAIL", f"TP เพี้ยน ปิดลิ้นแล้ว {on['tp']}% ต้อง 0%")
        if snap['tp'] < 70: return ("FAIL", f"TP เปิดไม่สุด บิดสุดได้แค่ {snap['tp']}%")
        return ("PASS", f"TP ปกติ 0% -> {snap['tp']}%")

    def judge_map(self, on, idle):
        if on['map'] < 90: return ("FAIL", f"MAP เพี้ยน ดับเครื่องต้อง 100kPa ตอนนี้ {on['map']}")
        if idle['map'] > 50: return ("FAIL", f"MAP {idle['map']}kPa สูง - วาล์วรั่ว/กำลังอัดหาย ไม่ใช่ MAP พัง อย่าเพิ่งเปลี่ยน MAP")
        return ("PASS", f"MAP ปกติ {idle['map']}kPa")

    def judge_o2(self, samples):
        # samples = ค่า O2 10 วิ ต้องสวิง 0.1-0.9
        if max(samples)-min(samples) < 0.2:
            return ("FAIL", "O2 ตาย ค้างไม่สวิง")
        return ("PASS", "O2 สวิงปกติ")
