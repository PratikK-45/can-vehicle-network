#!/usr/bin/env python3
"""
validate_dbc.py

Task 4 deliverable. Programmatically validates dbc/vehicle_network.dbc:
  1. The file parses without error.
  2. Every signal's min/max in the DBC matches the range required by the
     assignment spec (Task 5).
  3. Every message round-trips: encoding a signal's min and max value and
     decoding it back returns the same value (catches bit-width, scaling,
     and offset mistakes).
  4. Every message has a GenMsgCycleTime attribute set.

Exits 0 and prints PASS for every check on success, exits 1 on any failure.

Usage:
    python3 validate_dbc.py --dbc dbc/vehicle_network.dbc
"""

import argparse
import sys

import cantools

REQUIRED_RANGES = {
    "VehicleSpeed": (0, 120),
    "EngineRPM": (800, 5000),
    "CoolantTemp": (20, 120),
    "FuelLevel": (0, 100),
    "BatteryVoltage": (11, 15),
    "AmbientTemp": (-40, 85),
}


def check(condition: bool, description: str, failures: list):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {description}")
    if not condition:
        failures.append(description)


def main():
    parser = argparse.ArgumentParser(description="Validate vehicle_network.dbc")
    parser.add_argument("--dbc", default="dbc/vehicle_network.dbc")
    args = parser.parse_args()

    failures = []

    try:
        db = cantools.database.load_file(args.dbc)
    except Exception as exc:
        print(f"[FAIL] DBC failed to parse: {exc}")
        sys.exit(1)
    print(f"[PASS] DBC parsed: {len(db.messages)} messages")

    all_signals = {sig.name: (msg, sig) for msg in db.messages for sig in msg.signals}

    for name, (min_required, max_required) in REQUIRED_RANGES.items():
        check(name in all_signals, f"{name}: signal is defined in the DBC", failures)
        if name not in all_signals:
            continue
        _, sig = all_signals[name]
        check(
            sig.minimum == min_required and sig.maximum == max_required,
            f"{name}: range [{sig.minimum}, {sig.maximum}] matches required [{min_required}, {max_required}]",
            failures,
        )

    for name, (msg, sig) in all_signals.items():
        for value in (sig.minimum, sig.maximum):
            try:
                sample = {s.name: (s.minimum if s.minimum is not None else 0) for s in msg.signals}
                sample[name] = value
                encoded = msg.encode(sample)
                decoded = msg.decode(encoded)
                roundtrip_ok = abs(decoded[name] - value) <= (sig.scale or 1)
            except Exception as exc:
                roundtrip_ok = False
                print(f"    encode/decode error: {exc}")
            check(roundtrip_ok, f"{name}: round-trip encode/decode holds at {value} {sig.unit or ''}".strip(), failures)

    for msg in db.messages:
        cycle_time = msg.cycle_time
        check(bool(cycle_time), f"{msg.name}: GenMsgCycleTime attribute set ({cycle_time} ms)", failures)

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED.")
        sys.exit(1)
    else:
        print("All checks PASSED.")
        sys.exit(0)


if __name__ == "__main__":
    main()
