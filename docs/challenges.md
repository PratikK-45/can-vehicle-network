# Challenges 1–4

## Challenge 1 — Raw Data vs. Decoded Data
Capture the same traffic both ways:
```bash
python3 src/can_dashboard.py --interface udp_multicast --channel 239.0.0.1 --port 10000 --raw
python3 src/can_dashboard.py --interface udp_multicast --channel 239.0.0.1 --port 10000
```
**Raw view:** `0x100  8  17 01 BC 05 00 00 00 00` — an opaque byte payload.
**Decoded view (same frame):** `VehicleSpeed: 30.0 km/h`, `EngineRPM:
1468 rpm`.

**Explanation:** the CAN bus itself carries no metadata — only an
identifier and bytes. The raw bytes never change. What changes between
the two views is entirely the interpretation applied on top: the DBC
tells the decoder which bits belong to which signal, what scale/offset
to apply, and what unit to label it with. Without the DBC, `17 01` is
just two bytes; with it, it's unambiguously "30.0 km/h."

## Challenge 2 — Modify the DBC
Example change: in `dbc/vehicle_network.dbc`, change `CoolantTemp`'s
factor from `1` to `0.5`:
```
SG_ CoolantTemp : 0|8@1+ (0.5,0) [20|120] "degC" ECU_Dashboard
```
Restart `can_dashboard.py` without changing the transmitter.

**Observed:** the raw byte on the wire is identical (the transmitter
still encodes the same underlying value the same way), but the decoded
value in the dashboard is now half what it was — because decoding now
applies a different scale to the same raw byte.

**If the DBC is incorrect** (out of sync with what the transmitter
actually implements, wrong offset, wrong byte order, etc.), the decoder
does not raise an error — it produces a plausible-looking but wrong
engineering value with no indication anything is off. This is exactly
what `src/validate_dbc.py` (Task 4) exists to catch before deployment,
and it's why DBC version control matters on real vehicle programs: a
stale DBC fails silently, not loudly.

## Challenge 3 — Add a New Signal (Ambient Temperature)
Already implemented across every layer:
- **DBC:** `AmbientTemp` in message `EngineTemp_Fuel` (`0x101`), byte 2,
  signed 8-bit, offset -40, range -40..85 °C.
- **Transmitter:** `can_transmitter.py` generates it via the same
  bounded random-walk pattern as the other signals.
- **Dashboard:** `can_dashboard.py` displays it as "Ambient Temperature."
- **Validation:** covered by `src/validate_dbc.py`.

This demonstrates the full change-propagation path a new signal requires
in a real CAN database: DBC → ECU implementation → decoding tool, all
kept in sync.

## Challenge 4 — AI Review
Claude was used to review the DBC and code for errors, inefficient
layout, missing documentation, and naming. Concrete findings the review
(combined with actual execution, not just reading) surfaced:
- Two signals (`VehicleSpeed`, `BatteryVoltage`) were initially undersized
  for their required range given their scaling factor — the kind of
  mistake that's easy to miss reading DBC text but is caught immediately
  by an execution-based round-trip check.
- A missing `BU_:` node table caused a parse failure.
- Suggested clearer signal-level comments (`CM_ SG_`) explaining
  real-world convention differences, e.g. noting that production ECUs
  typically offset coolant temperature by -40 even though this project
  uses offset 0 for simplicity — now documented in the DBC's comments.

**Evaluation:** the AI review was genuinely useful for structural DBC
requirements and for suggesting where documentation was thin, but the
range/scaling bug was only confirmed as real (not just a hypothetical
AI suggestion) once verified by actually running `validate_dbc.py`
against it. AI review is a good first pass; execution-based validation
is what makes a correction trustworthy.
