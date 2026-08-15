# Task 2 — CAN Message Design / Signal Definition Document

Three CAN messages carry the five (six, after Challenge 3) vehicle
signals. Grouping is by subsystem/update-rate: chassis dynamics (fast),
powertrain thermal/fuel (medium), electrical (slow) — a common OEM
pattern that keeps bus load proportional to how quickly each signal
actually changes.

## Message 0x100 — `VehicleSpeed_RPM` (8 bytes, 100 ms cycle, Tx: ECU_Transmitter)

| Signal | Start Bit | Length | Byte Order | Data Type | Factor | Offset | Min | Max | Unit |
|---|---|---|---|---|---|---|---|---|---|
| VehicleSpeed | 0 | 16 | Little-endian (Intel) | Unsigned | 0.1 | 0 | 0 | 120 | km/h |
| EngineRPM | 16 | 16 | Little-endian (Intel) | Unsigned | 1 | 0 | 800 | 5000 | rpm |

## Message 0x101 — `EngineTemp_Fuel` (8 bytes, 200 ms cycle, Tx: ECU_Transmitter)

| Signal | Start Bit | Length | Byte Order | Data Type | Factor | Offset | Min | Max | Unit |
|---|---|---|---|---|---|---|---|---|---|
| CoolantTemp | 0 | 8 | Little-endian (Intel) | Unsigned | 1 | 0 | 20 | 120 | degC |
| FuelLevel | 8 | 8 | Little-endian (Intel) | Unsigned | 1 | 0 | 0 | 100 | % |
| AmbientTemp *(Challenge 3)* | 16 | 8 | Little-endian (Intel) | Signed | 1 | -40 | -40 | 85 | degC |

## Message 0x102 — `BatteryStatus` (8 bytes, 500 ms cycle, Tx: ECU_Transmitter)

| Signal | Start Bit | Length | Byte Order | Data Type | Factor | Offset | Min | Max | Unit |
|---|---|---|---|---|---|---|---|---|---|
| BatteryVoltage | 0 | 16 | Little-endian (Intel) | Unsigned | 0.01 | 0 | 11 | 15 | V |

## Design notes
- **16-bit resolution for VehicleSpeed and BatteryVoltage** was chosen over
  8-bit so the 0.1 km/h and 0.01 V scaling factors don't need to compress
  a wide range into 256 raw steps — an 8-bit field with those factors
  would top out at 25.5 km/h / 2.55 V, well under the required range.
- **CoolantTemp uses factor 1 / offset 0** for simplicity in this exercise
  (0-120 °C fits directly in an unsigned byte). Production ECUs commonly
  use offset -40 on a single byte to cover the full -40..215 °C range —
  noted in the DBC comments and demonstrated on `AmbientTemp` instead,
  which does use a -40 offset with a signed byte, per Challenge 3.
- **EngineRPM as a full unsigned 16-bit word with factor 1** gives 1 rpm
  resolution across 800-5000, more than sufficient and simple to encode.
- Unused DLC padding (e.g., bytes 4-7 of message 0x100) is reserved for
  future signals, consistent with common OEM practice of not fully
  packing early message revisions.
