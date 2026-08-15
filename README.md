# Vehicle Information Network — AI-Assisted DBC Generation and CAN Data Visualization Using SocketCAN

A CAN database (DBC), SocketCAN traffic generator, and live decoding
dashboard for a simulated Vehicle Information Network, built for
**Problem Statement 3**. Five vehicle signals (Vehicle Speed, Engine RPM,
Coolant Temperature, Fuel Level, Battery Voltage), plus Ambient
Temperature added per Challenge 3, are transmitted over CAN and decoded
back into engineering units using the DBC.

## Repository layout
```
.
├── dbc/
│   └── vehicle_network.dbc       # CAN database (Task 2, Task 3)
├── src/
│   ├── can_transmitter.py        # SocketCAN transmitter / signal generator (Task 5)
│   ├── can_dashboard.py          # Receiver, decoder, live dashboard, raw view (Task 6, 7, Challenge 1)
│   └── validate_dbc.py           # Automated DBC validation (Task 4)
├── docs/
│   ├── task1_dbc_overview.md      # Task 1: what/why/how of DBC files
│   ├── task2_signal_design.md     # Task 2: full signal/bit layout table
│   ├── task4_validation.md        # Task 4: validation methodology and results
│   ├── ai_usage_report.md         # Task 3: AI tool, prompts, outputs, corrections
│   ├── challenges.md              # Challenges 1–4, with commands and findings
│   ├── technical_report.md        # Final technical report
│   └── screenshots/
│       └── dashboard_and_raw_traffic.png   # Live decoded dashboard + raw frame view
├── requirements.txt
└── README.md
```

## Requirements traceability
| Assignment item | Where it's satisfied |
|---|---|
| Task 1 — DBC file summary | `docs/task1_dbc_overview.md` |
| Task 2 — Signal definition document | `docs/task2_signal_design.md` |
| Task 3 — AI-assisted DBC development + AI usage report | `dbc/vehicle_network.dbc`, `docs/ai_usage_report.md` |
| Task 4 — DBC validation | `src/validate_dbc.py`, `docs/task4_validation.md` |
| Task 5 — SocketCAN integration | `src/can_transmitter.py` |
| Task 6 — CAN data visualization | "Visualize with a CAN analysis tool" below |
| Task 7 — Signal monitoring dashboard | `src/can_dashboard.py` |
| Challenge 1 — Raw vs. decoded | `src/can_dashboard.py --raw`, `docs/challenges.md` |
| Challenge 2 — Modify the DBC | `docs/challenges.md` |
| Challenge 3 — Add a new signal (Ambient Temperature) | `dbc/vehicle_network.dbc`, `src/can_transmitter.py`, `src/can_dashboard.py`, `docs/challenges.md` |
| Challenge 4 — AI review | `docs/challenges.md`, `docs/ai_usage_report.md` |
| Deliverable: DBC file | `dbc/vehicle_network.dbc` |
| Deliverable: Source code | `src/` |
| Deliverable: AI usage report | `docs/ai_usage_report.md` |
| Deliverable: Technical report | `docs/technical_report.md` |
| Deliverable: Demonstration | "Demonstration checklist" below |

## Signal summary
| Signal | Message | Range | Unit |
|---|---|---|---|
| Vehicle Speed | `0x100 VehicleSpeed_RPM` | 0 – 120 | km/h |
| Engine RPM | `0x100 VehicleSpeed_RPM` | 800 – 5000 | rpm |
| Coolant Temperature | `0x101 EngineTemp_Fuel` | 20 – 120 | °C |
| Fuel Level | `0x101 EngineTemp_Fuel` | 0 – 100 | % |
| Ambient Temperature *(Challenge 3)* | `0x101 EngineTemp_Fuel` | -40 – 85 | °C |
| Battery Voltage | `0x102 BatteryStatus` | 11 – 15 | V |

Full bit-level layout: `docs/task2_signal_design.md`.

## Setup

```bash
git clone <this-repo-url>
cd <repo-directory>
python3 -m pip install -r requirements.txt
```

If you get an `externally-managed-environment` error:
```bash
python3 -m pip install -r requirements.txt --break-system-packages
```

Two ways to get a working CAN interface, depending on your environment:

### Option A — Native Linux (or a Linux VM), using real SocketCAN
```bash
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0
```
Verify: `ip link show vcan0` should report state `UP` or `UNKNOWN`.

### Option B — WSL2 Ubuntu (no `vcan` kernel module available)
Stock WSL2 kernels don't ship the `vcan` driver, so `sudo ip link add
dev vcan0 type vcan` fails with `Error: Unknown device type.` Use the
`udp_multicast` backend instead — no kernel driver required, works
across separate terminals on the same machine:
```bash
python3 -m pip install msgpack --break-system-packages
```
Then pass `--interface udp_multicast --channel 239.0.0.1 --port 10000`
to every command below instead of `--channel vcan0`.

## Run it

**Terminal 1 — transmitter (Task 5):**
```bash
python3 src/can_transmitter.py --channel vcan0 --dbc dbc/vehicle_network.dbc
# WSL2: python3 src/can_transmitter.py --interface udp_multicast --channel 239.0.0.1 --port 10000 --dbc dbc/vehicle_network.dbc
```

**Terminal 2 — decoded dashboard (Task 7):**
```bash
python3 src/can_dashboard.py --channel vcan0 --dbc dbc/vehicle_network.dbc
# WSL2: python3 src/can_dashboard.py --interface udp_multicast --channel 239.0.0.1 --port 10000 --dbc dbc/vehicle_network.dbc
```

**Terminal 3 — raw frames, for Challenge 1:**
```bash
python3 src/can_dashboard.py --channel vcan0 --raw
# WSL2: python3 src/can_dashboard.py --interface udp_multicast --channel 239.0.0.1 --port 10000 --raw
```

**Validate the DBC (Task 4):**
```bash
python3 src/validate_dbc.py --dbc dbc/vehicle_network.dbc
```

## Visualize with a CAN analysis tool (Task 6)
`dbc/vehicle_network.dbc` is a standard Vector-format DBC.

- **On native Linux with `vcan0`:** open SavvyCAN or BUSMASTER, import
  the DBC, then connect the tool directly to the `vcan0` SocketCAN
  device while the transmitter is running.
- **On WSL2 (no SocketCAN available to the GUI tool):** log a trace
  file instead, then import that into the tool:
  ```bash
  python3 src/can_dashboard.py --interface udp_multicast --channel 239.0.0.1 --port 10000 --log trace.log
  ```
  This writes frames in `candump` text format (`(timestamp) can0 ID#DATA`),
  which SavvyCAN and most CAN tools can import as a trace/log file. Import
  `dbc/vehicle_network.dbc` first, then load `trace.log`, to see decoded
  signal names, engineering values, units, and per-message activity.

## Demonstration checklist
Everything the assignment asks you to demonstrate, and how to produce it:
1. **SocketCAN message transmission** — Terminal 1 running, printing `[can_transmitter] Sending...`.
2. **Raw CAN traffic** — Terminal 3 (`--raw`), or `candump vcan0` if `can-utils` is installed. See `docs/screenshots/dashboard_and_raw_traffic.png`.
3. **DBC import** — import `dbc/vehicle_network.dbc` into SavvyCAN/BUSMASTER as above.
4. **Signal decoding** — Terminal 2's live dashboard, or the imported tool's decoded view. See `docs/screenshots/dashboard_and_raw_traffic.png`.
5. **Signal visualization** — the tool's decoded signal list / graph view.
6. **DBC modification and impact** — follow Challenge 2 in `docs/challenges.md`.
7. **AI-assisted DBC generation process** — `docs/ai_usage_report.md`.

## Testing performed
- `dbc/vehicle_network.dbc` parses cleanly with `cantools` and passes every check in `src/validate_dbc.py`.
- `can_transmitter.py` and `can_dashboard.py` were run as two independent
  OS processes over `udp_multicast` and confirmed to exchange and
  correctly decode live traffic end to end.
- The decoded output for a sample frame matches the assignment's own
  worked example (`0x100` frame decoding to `VehicleSpeed: 30.0 km/h`).
