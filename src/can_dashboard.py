#!/usr/bin/env python3
"""
can_dashboard.py

Receives CAN traffic and either:
  - decodes it via dbc/vehicle_network.dbc and renders a live dashboard (default), or
  - prints raw undecoded frames (--raw), for the raw-vs-decoded comparison, or
  - logs raw frames to a candump-format trace file (--log FILE) for import into
    a CAN analysis tool that can't attach to the live interface directly.

Backends: --interface socketcan | udp_multicast | virtual (see README.md).
"""

import argparse
import os
import time

import can
import cantools


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def render_dashboard(values: dict, msg_counts: dict, start_time: float):
    clear_screen()
    uptime = time.time() - start_time
    print("=" * 52)
    print(" VEHICLE INFORMATION NETWORK - LIVE DASHBOARD")
    print("=" * 52)
    print(f" Uptime: {uptime:6.1f}s")
    print("-" * 52)
    print(f" Speed               : {values.get('VehicleSpeed', 0):6.1f} km/h")
    print(f" Engine RPM          : {values.get('EngineRPM', 0):6.0f} rpm")
    print(f" Coolant Temperature : {values.get('CoolantTemp', 0):6.0f} degC")
    print(f" Fuel Level          : {values.get('FuelLevel', 0):6.0f} %")
    print(f" Ambient Temperature : {values.get('AmbientTemp', 0):6.0f} degC")
    print(f" Battery Voltage     : {values.get('BatteryVoltage', 0):6.2f} V")
    print("-" * 52)
    print(" Message activity (frames received):")
    for name, count in msg_counts.items():
        print(f"   {name:<20s}: {count}")
    print("=" * 52)
    print(" Ctrl+C to stop")


def run_dashboard(bus: can.Bus, db: cantools.database.Database):
    values = {}
    msg_counts = {msg.name: 0 for msg in db.messages}
    start_time = time.time()
    last_render = 0.0

    for frame in bus:
        try:
            message = db.get_message_by_frame_id(frame.arbitration_id)
        except KeyError:
            continue

        values.update(db.decode_message(frame.arbitration_id, frame.data))
        msg_counts[message.name] += 1

        now = time.time()
        if now - last_render > 0.15:
            render_dashboard(values, msg_counts, start_time)
            last_render = now


def run_raw(bus: can.Bus, log_path: str | None):
    log_file = open(log_path, "w") if log_path else None
    print("[can_dashboard] Raw frame view. Ctrl+C to stop.")
    print(f"{'ID':<8}{'DLC':<5}DATA")
    try:
        for frame in bus:
            data_hex = " ".join(f"{b:02X}" for b in frame.data)
            print(f"0x{frame.arbitration_id:03X}  {frame.dlc:<5}{data_hex}")
            if log_file:
                # candump text format: timestamp interface ID#DATA
                log_file.write(f"({frame.timestamp:.6f}) can0 {frame.arbitration_id:03X}#{frame.data.hex().upper()}\n")
                log_file.flush()
    finally:
        if log_file:
            log_file.close()


def main():
    parser = argparse.ArgumentParser(description="Vehicle Information Network CAN dashboard / receiver")
    parser.add_argument("--dbc", default="dbc/vehicle_network.dbc")
    parser.add_argument("--channel", default="vcan0")
    parser.add_argument("--interface", default="socketcan",
                         choices=["socketcan", "udp_multicast", "virtual"])
    parser.add_argument("--port", type=int, default=10000, help="udp_multicast only")
    parser.add_argument("--raw", action="store_true", help="show raw undecoded frames")
    parser.add_argument("--log", metavar="FILE", help="log raw frames to a candump-format trace file (implies --raw)")
    args = parser.parse_args()

    bus_kwargs = {"channel": args.channel, "interface": args.interface}
    if args.interface == "udp_multicast":
        bus_kwargs["port"] = args.port
    bus = can.Bus(**bus_kwargs)

    try:
        if args.raw or args.log:
            run_raw(bus, args.log)
        else:
            db = cantools.database.load_file(args.dbc)
            run_dashboard(bus, db)
    except KeyboardInterrupt:
        print("\n[can_dashboard] Stopped.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
