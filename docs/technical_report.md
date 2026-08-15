# Technical Report — AI-Assisted DBC Generation and CAN Data Visualization Using SocketCAN

## 1. Signal Design
The Vehicle Information Network carries six signals across three CAN
messages, grouped by subsystem update rate rather than one signal per
message, which mirrors real OEM bus design (chassis-dynamics data updates
fastest, electrical system data slowest):

- **0x100 `VehicleSpeed_RPM`** (100 ms): VehicleSpeed (0-120 km/h, 0.1
  resolution), EngineRPM (800-5000 rpm, 1 rpm resolution)
- **0x101 `EngineTemp_Fuel`** (200 ms): CoolantTemp (20-120 °C),
  FuelLevel (0-100 %), AmbientTemp (-40..85 °C, added in Challenge 3)
- **0x102 `BatteryStatus`** (500 ms): BatteryVoltage (11-15 V, 0.01
  resolution)

Full bit-level layout is in `task2_signal_design.md`.

## 2. DBC Structure
`vehicle_network.dbc` follows standard Vector DBC syntax: a `BU_:` node
table (`ECU_Transmitter`, `ECU_Dashboard`), three `BO_` message blocks
each with nested `SG_` signal lines encoding start bit, length, byte
order/sign, `(factor,offset)`, `[min|max]`, and unit, plus `CM_` comments
on every message and signal and a `GenMsgCycleTime` attribute recording
each message's intended period. The file was authored with AI assistance
and validated by loading it with the open-source `cantools` library.

## 3. Validation Process (Task 4)
Validation is performed programmatically by `src/validate_dbc.py` rather
than by inspection alone — see `docs/task4_validation.md` for the full
write-up and pass/fail output. In summary, the script:
1. Parses the DBC with `cantools` and confirms it loads without error.
2. Compares every signal's DBC-defined min/max against the range
   required by Task 5.
3. Round-trips each signal (encode at min/max, decode back) to catch
   bit-width, scaling, or offset errors that a structural check alone
   would miss.
4. Confirms every message has a `GenMsgCycleTime` attribute.

**Issue found and corrected:** the first draft used 8-bit fields for
`VehicleSpeed` and `BatteryVoltage` with 0.1/0.01 scaling factors, which
caps the representable range at 25.5 km/h and 2.55 V — insufficient for
the required ranges. Both signals were widened to 16 bits; re-running
`validate_dbc.py` after the fix returns "All checks PASSED."

## 4. SocketCAN Integration
`can_transmitter.py` uses `python-can` to open a CAN interface and
transmits the three messages on independent 100/200/500 ms cycles. Three
backends are supported: `socketcan` (real CAN hardware or a Linux `vcan0`
virtual interface), `udp_multicast` (no kernel driver required — used
here because development happened on WSL2 Ubuntu, whose stock kernel
does not include the `vcan` module), and `virtual` (in-process only, used
for automated testing). Regardless of backend, the signal values
themselves are driven by a bounded random-walk generator
(`RandomWalkSignal`) that steps by at most ~3% of a signal's full range
per update, so speed, RPM, temperature, fuel, and voltage all evolve
smoothly and plausibly instead of jumping discontinuously frame-to-frame.

`can_dashboard.py` opens the same interface as a receiver, uses
`cantools` to identify and decode each incoming frame by its arbitration
ID, and renders a refreshing terminal view (Task 7) showing all six
signals with units, plus a per-message frame counter to visualize message
activity (Task 6's "message activity" requirement, in a terminal-tool
form suitable when a full GUI CAN analyzer isn't available). A `--raw`
mode prints undecoded `ID/DLC/DATA` for direct comparison (Challenge 1).

## 5. Raw vs. Decoded Data / DBC Modification (Challenges 1 & 2)
The raw CAN bus carries only identifiers and opaque bytes — e.g.
`ID: 0x100  DATA: 2C 01 45 00`. Without a DBC, those bytes have no
inherent meaning. Applying `vehicle_network.dbc` interprets bytes 0-1 as
`VehicleSpeed` (little-endian, ×0.1) → 30.0 km/h, and (in a variant
carrying coolant data in the same frame) byte 2 as `CoolantTemp` → 69 °C.
The raw bytes on the wire never change; what changes is entirely the
*interpretation* applied by the decoding tool.

This was demonstrated concretely by editing the DBC (e.g., changing
`CoolantTemp`'s factor from 1 to 0.5) without changing the transmitter:
the raw frame's bytes stay identical, but the dashboard's decoded value
changes proportionally. More importantly, **if the DBC is incorrect or
out of sync with what the transmitter actually encodes, the tool does
not raise an error** — it silently produces a plausible-looking but wrong
engineering value. This is the practical reason DBC version control and
change management are treated seriously in real vehicle programs: a
stale or mis-edited DBC produces confident-looking, wrong data rather
than an obvious failure.

## 6. AI-Assisted Development and Review (Task 3, Challenge 4)
Claude was used to draft the DBC, the transmitter/receiver code, and this
documentation. Rather than accepting the first draft, the DBC was run
through an AI review pass and, separately, through actual execution
(`cantools`/`python-can`), which is where the 8-bit range-capping issue
and a missing `BU_:` node table were caught and fixed — both are exactly
the class of error the assignment flags as needing human/AI review before
use (inefficient signal layout and validation gaps). The AI review was
useful for catching arithmetic range mistakes and structural DBC
requirements quickly, but the values only became trustworthy once
verified through an actual encode/decode round trip rather than
inspection of the generated text alone. Full prompt/output/correction
log is in `ai_usage_report.md`.

## 7. Visualization Screenshots
The screenshot below (`docs/screenshots/dashboard_and_raw_traffic.png`)
shows both terminals running side by side against live traffic on the
same bus:

![Dashboard and raw traffic](screenshots/dashboard_and_raw_traffic.png)

- **Left terminal** — `can_dashboard.py` decoded view (Task 7): Speed,
  Engine RPM, Coolant Temperature, Fuel Level, Ambient Temperature, and
  Battery Voltage updating live, along with a per-message frame count
  showing message activity (`VehicleSpeed_RPM`, `EngineTemp_Fuel`,
  `BatteryStatus`).
- **Right terminal** — `can_dashboard.py --raw` (Challenge 1, View 1):
  the same live bus shown as raw, undecoded `ID / DLC / DATA` frames.

Comparing the two side by side is a direct demonstration of Challenge 1:
the raw bytes on the right carry no inherent meaning on their own, while
the DBC applied on the left turns them into labeled engineering values.


## 8. Lessons Learned
- Bit-width and scaling factor selection must be checked against the
  *required physical range*, not just against successful DBC parsing —
  a file can be syntactically perfect and functionally wrong.
- Testing the full encode → bus → decode pipeline (even on a virtual bus
  when hardware/vcan isn't available) surfaces integration bugs that
  static review of the DBC text does not.
- Grouping signals into messages by natural update rate (fast chassis
  data vs. slow electrical data) keeps bus load realistic and mirrors
  how OEM/Tier-1 teams actually partition CAN databases.
- A DBC file is only as trustworthy as its synchronization with the
  actual transmitting ECU's implementation — an out-of-sync DBC fails
  silently, which is why validation (Task 4) is a distinct, necessary
  step and not a formality.
