"""Offline topology checks only. This script does not run a Wokwi emulator."""
import json
import re
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "diagram.json").read_text())
all_parts = {p["id"]: p["type"] for p in data["parts"]}
assert len(all_parts) == len(data["parts"]) == 9
assert all_parts["esp"] == "board-esp32-s3-devkitc-1"
assert all_parts["face"] == "board-ssd1306"
assert all_parts["imu"] == "wokwi-mpu6050"
assert all_parts["left"] == all_parts["right"] == "wokwi-neopixel"
pins = dict(re.findall(r"(\w+) = ([\dA-Fx]+)", (root / "../../firmware/include/pins.h").read_text()))
manifest = json.loads((root / "../bom/parts.json").read_text())
nets = {p["ref"]: p["pins"] for p in manifest}
# ESP32-S3-WROOM-1 datasheet, module pin definitions (number != GPIO).
module_pad = {4:"4", 16:"9", 17:"10", 8:"12", 9:"17"}
for candidate, net in {"touchPad":"TOUCH", "data":"RGB", "piezo":"PIEZO",
                       "sda":"SDA", "scl":"SCL"}.items():
    assert nets["U1"][module_pad[int(pins[candidate])]] == net, candidate
assert (nets["U1"]["13"], nets["U1"]["14"]) == ("ESP_D-", "ESP_D+")
assert nets["U4"]["9"] == "GND" and int(pins["imu"], 0) == 0x68
assert nets["U5"]["2"] == "+3V3" and nets["U5"]["5"] == "GND"
assert int(pins["environment"], 0) == 0x76
for part, scl, sda in [("U4","23","24"), ("U5","4","3"), ("J2","3","4")]:
    assert nets[part][scl] == "SCL" and nets[part][sda] == "SDA", part
assert int(data["parts"][1]["attrs"]["i2cAddress"], 0) == int(pins["oled"], 0)
print("PASS firmware GPIO, native USB and I2C manifest checks")
connections = {frozenset(line[:2]) for line in data["connections"]}

def link(start, end):
    assert frozenset((start, end)) in connections, (start, end)

for part in ["face", "imu", "temperature", "humidity"]:
    link("esp:3V3.1", part + ":VCC")
    link("esp:GND.1", part + ":GND")
for part in ["left", "right"]:
    link("esp:5V", part + ":VDD")
    link("esp:GND.1", part + ":VSS")
for part in ["face", "imu"]:
    for name in ["sda", "scl"]:
        link("esp:" + pins[name], part + ":" + name.upper())
for name, endpoint in {"touchPad":"touch:1.r", "data":"left:DIN", "piezo":"tone:2",
                       "temperature":"temperature:SIG", "humidity":"humidity:SIG"}.items():
    link("esp:" + pins[name], endpoint)
for endpoint in ["touch:2.r", "tone:1", "imu:AD0"]:
    link("esp:GND.1", endpoint)
link("left:DOUT", "right:DIN")
link("esp:TX", "$serialMonitor:RX")
link("esp:RX", "$serialMonitor:TX")
assert len(connections) == len(data["connections"]) == 27
print("PASS static wiring, 9 parts, 27 connections, pins.h correspondence")
config = tomllib.loads((root / "wokwi.toml").read_text())["wokwi"]
for key, signature in [("firmware", b"\xe9"), ("elf", b"\x7fELF")]:
    path = root / config[key]
    with path.open("rb") as f:
        assert f.read(len(signature)) == signature
    print(f"PASS {key} path and signature, {path.stat().st_size} bytes")
