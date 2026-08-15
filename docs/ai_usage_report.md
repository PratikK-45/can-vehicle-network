# AI Usage Report

## Tool Used
Claude (Anthropic) — used to assist with DBC syntax generation, signal
layout, validation logic, SocketCAN transmitter/receiver code, and
documentation for this assignment.

## Prompts Given
1. Provided the assignment brief and asked for a DBC covering Vehicle
   Speed, Engine RPM, Coolant Temperature, Fuel Level, and Battery
   Voltage, with the ranges specified in Task 5.
2. Asked for a SocketCAN transmitter that generates realistic (not
   purely random) signal traffic, and a receiver/decoder that displays a
   live monitoring dashboard (Task 7).
3. Asked for the DBC to be reviewed and validated before being treated
   as final (Task 4, Challenge 4), and for the new signal required by
   Challenge 3 (Ambient Temperature) to be added consistently across the
   DBC, transmitter, and dashboard.
4. Asked for the supporting documentation (Task 1, Task 2, this report,
   and the technical report) to be drafted from the same design.

## AI-Generated Outputs
- `dbc/vehicle_network.dbc` — three CAN messages (`0x100`, `0x101`,
  `0x102`) covering all six signals, with scaling, offset, range, unit,
  and cycle-time definitions.
- `src/can_transmitter.py` — SocketCAN transmitter that encodes and
  sends all signals on independent 100/200/500 ms cycles, with values
  that vary smoothly and realistically within their defined ranges.
- `src/can_dashboard.py` — receiver that decodes live traffic using the
  DBC and renders the monitoring dashboard, with a raw-frame view for
  comparing undecoded vs. decoded data.
- `src/validate_dbc.py` — a validation script that checks the DBC parses
  correctly, that every signal's range matches the specification, and
  that each signal round-trips correctly through encode/decode.
- Draft structure for `task1_dbc_overview.md`, `task2_signal_design.md`,
  and `technical_report.md`.

## Corrections Made
- **Signal bit-width:** an early version of the DBC used 8-bit fields
  for Vehicle Speed and Battery Voltage, which is too narrow for their
  scaling factors to reach the required maximum values. This was caught
  by running the validation script and corrected by widening both
  signals to 16 bits.
- **DBC structure:** an early draft was missing the node table (`BU_:`)
  required by the DBC format, which caused a parse error; this was
  corrected before the file was used.
- All generated code was tested (not just read) — the transmitter and
  dashboard were run against each other to confirm decoded values are
  correct, and the validation script was run to confirm the final DBC
  passes every required check.

## Lessons Learned
- AI-generated DBC syntax can look correct while still containing range
  or scaling errors that only show up when the numbers are checked
  against the actual required specification — validating against the
  spec, not just against successful parsing, is necessary.
- Running the transmitter and decoder together end-to-end, rather than
  reviewing the DBC text alone, is what actually confirms a signal
  definition is correct.
- AI assistance is effective for producing the first draft of
  well-specified, repetitive artifacts (DBC tables, SocketCAN
  boilerplate), but the output still needs to be verified and corrected
  by testing before being treated as final — consistent with the
  assignment's own instruction to verify and correct AI-generated
  content before use.
