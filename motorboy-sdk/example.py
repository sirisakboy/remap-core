# เทสกับ ELM327 ตัวถูก 150 บาท
from transport.elm327_cheap import CheapELM327
from core.ecu import MotorBoyECU
from core.sensor_doctor import SensorDoctor

elm = CheapELM327(port="/dev/rfcomm0")
elm.connect()
ecu = MotorBoyECU(elm)
doctor = SensorDoctor(ecu)

print("อ่าน DTC:", ecu.read_dtc())
print("Live Data:", ecu.live_data())
print("เช็ค EOT:", doctor.judge_eot({'eot':32,'iat':31}, {'eot':85}))
