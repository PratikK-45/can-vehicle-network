#!/usr/bin/env python3
"""
can_transmitter.py

Periodically transmits the Vehicle Information Network signals defined in
dbc/vehicle_network.dbc:
    0x100 VehicleSpeed_RPM  (VehicleSpeed, EngineRPM)
    0x101 EngineTemp_Fuel   (CoolantTemp, FuelLevel, AmbientTemp)
    0x102 BatteryStatus     (BatteryVoltage)

Each signal follows a bounded random walk so values change smoothly and
realistically instead of jumping between frames.

Backends supported via --interface:
    socketcan      real CAN or vcan0 (Linux only, requires the vcan kernel module)
    udp_multicast  no kernel driver required, works on WSL2 (requires msgpack)
    virtual        in-process only, useful for quick local tests

See README.md for full setup instructions.
"""

import argparse
import random
import time

import can
import cantools


class RandomWalkSignal:
    def __init__(self, minimum, maximum, start=None, max_step_fraction=0.03):
        self.minimum = minimum
        self.maximum = maximum
        self.value = start if start is not None else (minimum + maximum) / 2
        self.max_step = (maximum - minimum) * max_step_fraction

    def step(self):
        delta = random.uniform(-self.max_step, self.max_step)
        self.value = min(self.maximum, max(self.minimum, self.value + delta))
        return self.value


def build_bus(channel: str, interface: str, bitrate: int, port: int) -> can.Bus:
    kwargs = {"channel": channel, "interface": interface}
    if interface == "socketcan":
        kwargs["bitrate"] = bitrate
    elif interface == "udp_multicast":
        kwargs["port"] = port
    return can.Bus(**kwargs)


def main():
    parser = argparse.ArgumentParser(description="Vehicle Information Network CAN transmitter")
    parser.add_argument("--dbc", default="dbc/vehicle_network.dbc")
    parser.add_argument("--channel", default="vcan0")
    parser.add_argument("--interface", default="socketcan",
                         choices=["socketcan", "udp_multicast", "virtual"])
    parser.add_argument("--bitrate", type=int, default=500000, help="socketcan only")
    parser.add_argument("--port", type=int, default=10000, help="udp_multicast only")
    parser.add_argument("--period", type=float, default=0.1)
    args = parser.parse_args()

    db = cantools.database.load_file(args.dbc)
    msg_speed_rpm = db.get_message_by_name("VehicleSpeed_RPM")
    msg_temp_fuel = db.get_message_by_name("EngineTemp_Fuel")
    msg_battery = db.get_message_by_name("BatteryStatus")

    signals = {
        "VehicleSpeed": RandomWalkSignal(0, 120, start=30),
        "EngineRPM": RandomWalkSignal(800, 5000, start=1500),
        "CoolantTemp": RandomWalkSignal(20, 120, start=70),
        "FuelLevel": RandomWalkSignal(0, 100, start=72),
        "AmbientTemp": RandomWalkSignal(-40, 85, start=22),
        "BatteryVoltage": RandomWalkSignal(11, 15, start=12.5),
    }

    bus = build_bus(args.channel, args.interface, args.bitrate, args.port)
    print(f"[can_transmitter] Sending on '{args.channel}' via '{args.interface}'. Ctrl+C to stop.")

    last_sent = {"speed_rpm": 0.0, "temp_fuel": 0.0, "battery": 0.0}
    cycle_time = {"speed_rpm": 0.1, "temp_fuel": 0.2, "battery": 0.5}

    try:
        while True:
            now = time.monotonic()

            if now - last_sent["speed_rpm"] >= cycle_time["speed_rpm"]:
                data = msg_speed_rpm.encode({
                    "VehicleSpeed": round(signals["VehicleSpeed"].step(), 1),
                    "EngineRPM": int(signals["EngineRPM"].step()),
                })
                bus.send(can.Message(arbitration_id=msg_speed_rpm.frame_id, data=data, is_extended_id=False))
                last_sent["speed_rpm"] = now

            if now - last_sent["temp_fuel"] >= cycle_time["temp_fuel"]:
                data = msg_temp_fuel.encode({
                    "CoolantTemp": int(signals["CoolantTemp"].step()),
                    "FuelLevel": int(signals["FuelLevel"].step()),
                    "AmbientTemp": int(signals["AmbientTemp"].step()),
                })
                bus.send(can.Message(arbitration_id=msg_temp_fuel.frame_id, data=data, is_extended_id=False))
                last_sent["temp_fuel"] = now

            if now - last_sent["battery"] >= cycle_time["battery"]:
                data = msg_battery.encode({"BatteryVoltage": round(signals["BatteryVoltage"].step(), 2)})
                bus.send(can.Message(arbitration_id=msg_battery.frame_id, data=data, is_extended_id=False))
                last_sent["battery"] = now

            time.sleep(args.period)
    except KeyboardInterrupt:
        print("\n[can_transmitter] Stopped.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
