# Task 1 — Understanding DBC Files

## What is a DBC file?
A DBC ("DataBase CAN") file is a plain-text database, originally defined by
Vector Informatik, that describes the structure of the messages sent on a
CAN bus. It maps raw CAN identifiers and byte payloads to named,
engineering-unit signals (e.g. "byte 0-1 of ID 0x100" becomes
`VehicleSpeed` in km/h). It is the de-facto industry standard format used
across the automotive and commercial-vehicle industry.

## Why is it required?
CAN itself only transports an identifier and up to 8 (or 64, with CAN FD)
bytes of opaque binary payload — there is no self-describing metadata on
the wire. Without an external definition of how those bytes map to
physical quantities, a raw frame such as `ID: 0x100 DATA: 2C 01 45 00` is
meaningless. The DBC file supplies that missing context so that tools,
ECUs, and engineers can consistently interpret, generate, and validate CAN
traffic. It also acts as the single source of truth shared across OEM and
Tier-1 teams (systems, software, test, diagnostics) so everyone decodes
the bus the same way.

## What information does it contain?
A DBC file defines, per message:
- **Message name and CAN identifier** (standard 11-bit or extended 29-bit)
- **DLC** (data length in bytes) and **transmitting node**
- **Signals** within the message, each with:
  - Start bit and bit length
  - Byte order (Intel/little-endian or Motorola/big-endian)
  - Signedness (unsigned vs. two's complement signed)
  - **Scaling factor and offset** (raw-to-physical: `physical = raw * factor + offset`)
  - **Minimum/maximum physical range**
  - **Engineering unit** (km/h, rpm, °C, %, V, etc.)
  - Receiving node(s)
- Optional value tables (enumerations), comments/descriptions, and
  attributes such as cycle time (`GenMsgCycleTime`), used here to record
  each message's periodic transmission rate.

## How do CAN tools use DBC files?
Analysis and simulation tools (Vector CANalyzer/CANoe, BUSMASTER,
SavvyCAN, and libraries such as `cantools`/`python-can` used in this
assignment) load the DBC file and use it to:
- **Decode** incoming raw frames into human-readable signal values for
  live dashboards, logging, and diagnostics.
- **Encode** physical values into raw frames for simulation/test
  transmission (as done by `can_transmitter.py` in this project).
- **Validate** captured traffic against the expected ranges and cycle
  times, flagging out-of-range or missing messages.
- **Generate documentation** (interface control documents) directly from
  the database, keeping the spec and the implementation in sync.
