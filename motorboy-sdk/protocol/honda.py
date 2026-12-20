# Honda DTC Map - แปลโค้ดเป็นไทย + ราคา
HONDA_DTC_MAP = {
    "7-1":  {"name": "EOT Sensor", "th": "เซ็นเซอร์อุณหภูมิน้ำมันเครื่อง", "price": 650},
    "9-1":  {"name": "IAT Sensor", "th": "เซ็นเซอร์อากาศ", "price": 450},
    "12-1": {"name": "Injector", "th": "หัวฉีด", "price": 1200},
    "8-1":  {"name": "TP Sensor", "th": "เซ็นเซอร์ลิ้นเร่ง", "price": 850},
    "29-1": {"name": "IACV", "th": "มอเตอร์เดินเบา", "price": 950},
    "52-1": {"name": "CKP Sensor", "th": "เซ็นเซอร์ข้อเหวี่ยง", "price": 780},
    "1-1":  {"name": "MAP Sensor", "th": "เซ็นเซอร์แรงดัน", "price": 750},
    "21-1": {"name": "O2 Sensor", "th": "เซ็นเซอร์ไอเสีย", "price": 900},
}

def translate(code):
    return HONDA_DTC_MAP.get(code, {"name": code, "th": "โค้ดไม่รู้จัก เช็คคู่มือ", "price": 0})
