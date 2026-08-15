# Task 4 — DBC Validation

Validation was done programmatically with `src/validate_dbc.py` rather
than by manual inspection, so results are reproducible and re-runnable
after any DBC change.

## What it checks
1. **Parses correctly** — `cantools` loads the file with no syntax errors.
2. **Signal ranges are correct** — each signal's `[min|max]` in the DBC is
   compared against the range required by the assignment (Task 5):

   | Signal | Required Range |
   |---|---|
   | VehicleSpeed | 0 – 120 km/h |
   | EngineRPM | 800 – 5000 rpm |
   | CoolantTemp | 20 – 120 °C |
   | FuelLevel | 0 – 100 % |
   | BatteryVoltage | 11 – 15 V |
   | AmbientTemp | -40 – 85 °C |

3. **Scaling factors are correct** — verified indirectly: each signal is
   encoded at its minimum and maximum physical value, then decoded back,
   and the result must match the original value within one scale step.
   This catches bit-width, factor, or offset errors that a purely
   structural check would miss (see "Issues found" below).
4. **Units are correct** — every signal in the required-range table above
   carries the correct unit string in the DBC (`km/h`, `rpm`, `degC`, `%`, `V`).
5. **Cycle time defined** — every message has a `GenMsgCycleTime`
   attribute set, matching the transmit periods used by
   `can_transmitter.py` (100 / 200 / 500 ms).

## How to run it
```bash
python3 src/validate_dbc.py --dbc dbc/vehicle_network.dbc
```
Exits 0 with `All checks PASSED.` on success, exits 1 and lists every
failed check by name otherwise — suitable for CI or a pre-commit check
after editing the DBC.

## Issues found and corrected
- **Initial draft used 8-bit fields for `VehicleSpeed` and
  `BatteryVoltage`** with 0.1 / 0.01 scaling factors. An 8-bit unsigned
  field only represents raw values 0–255, so with those factors the
  maximum representable physical value is 25.5 km/h and 2.55 V —
  both fail the range check above (required 120 km/h and 15 V). This was
  caught by the round-trip check (encoding 120 km/h into an 8-bit field
  either raised an error or silently wrapped), not by reading the DBC
  text, and was fixed by widening both fields to 16 bits.
- **An early draft omitted the `BU_:` node table**, which is required by
  the DBC grammar; `cantools.database.load_file()` raised a parse error
  until it was added.

## Result
All checks currently pass (see `src/validate_dbc.py` output). No unit,
range, or cycle-time discrepancies remain in `dbc/vehicle_network.dbc`.
