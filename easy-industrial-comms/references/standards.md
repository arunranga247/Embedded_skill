# Communication standards: key facts and limits

Use the current edition of each specification for products; the numbers here are the ones
needed every day. The Modbus specifications are free from modbus.org.

Contents
1. Which standard covers what
2. RS-485 (TIA/EIA-485-A) electrical rules
3. Modbus serial line (RTU)
4. Modbus application protocol: function codes, limits, exceptions
5. Modbus data: addresses, types, word order
6. Modbus TCP
7. CAN (ISO 11898) and CANopen
8. Uplink: MQTT and OPC UA
9. Where to get the documents

---

## 1. Which standard covers what

| Standard | Covers |
|---|---|
| TIA/EIA-485-A (RS-485) | Electrical layer of a multi-drop differential bus: drivers, receivers, unit loads, common-mode range |
| TIA/EIA-422-B (RS-422) | One driver, up to 10 receivers, full duplex point-to-multipoint |
| TIA/EIA-232-F (RS-232) | Point-to-point, single-ended, short cables |
| Modbus Application Protocol Specification V1.1b3 | Function codes, data model, exception codes (PDU) |
| Modbus over Serial Line Specification and Implementation Guide V1.02 | RTU / ASCII framing, timing, CRC / LRC, wiring recommendations, defaults |
| Modbus Messaging on TCP/IP Implementation Guide V1.0b | MBAP header, port 502, connection handling |
| ISO 11898-1 / -2 | CAN data link (classic and CAN FD) / high-speed physical layer |
| CiA 301 | CANopen application layer (object dictionary, PDO, SDO, NMT, heartbeat) |
| SAE J1939 | CAN higher layer for vehicles and engines (diesel pump controllers often use it) |
| IEC 61158 / IEC 61784 | Industrial fieldbus families (PROFIBUS, PROFINET, EtherCAT and others) |
| MQTT 3.1.1 (OASIS, ISO/IEC 20922) / MQTT 5.0 (OASIS) | Publish / subscribe messaging to a broker (IoT uplink) |
| IEC 62541 (OPC UA) | Information model and secure client / server and pub-sub communication |
| Eclipse Sparkplug | MQTT topic and payload rules for industrial devices (birth / death certificates) |

## 2. RS-485 (TIA/EIA-485-A) electrical rules

| Item | Rule / value |
|---|---|
| Topology | **Daisy chain** (line). No star, no ring. Short stubs only |
| Devices | Up to **32 unit loads**; 1/4 and 1/8 unit-load transceivers allow 128 / 256 devices |
| Termination | Resistor equal to the cable impedance (usually **120 ohm**) at the **two ends** of the line only |
| Fail-safe bias | On **one** node: pull-up on the transceiver's A pin (non-inverting) and pull-down on its B pin, so an idle bus reads logic 1; at least 200 mV between A and B with both terminators fitted (or use transceivers with built-in fail-safe) |
| Receiver threshold | +/-200 mV |
| Common-mode range | -7 V to +12 V between any two devices' grounds: connect a **common (0 V) wire** |
| Length vs speed | Rule of thumb: up to about **1200 m at 100 kbit/s** and below; shorter at higher rates (about 10 Mbit/s for 12 m) |
| Cable | Twisted pair, 120 ohm characteristic impedance, shielded for industrial sites, plus a conductor for common |
| Shield | Earth at **one point** (usually the master end) to avoid ground-loop current; follow the site's earthing rules |
| Isolation | Isolated transceiver (and isolated supply) for long cables, different buildings or different power sources |
| Surge | TVS / GDT at the entry when cables run outside or between buildings |

Note on A/B naming: the standard names the lines A and B, but manufacturers disagree on which is
the "+" line. Label terminals with both forms (`A / D+ / TX+`), and when nothing works, swapping
A and B is a valid first test (it does no damage).

Stub length rule: a stub's signal delay should be well under the driver's rise time; at Modbus
rates (up to 115200 baud) stubs up to a few metres are usually fine, but keep them as short as
possible (`scripts/rs485_calc.py --baud 115200 --stub 2`).

## 3. Modbus serial line (RTU)

| Item | Value |
|---|---|
| Character | 11 bits: start + 8 data + parity + stop |
| Default | **19200 baud, even parity** (8E1). Even parity is the required default; no parity must use **2 stop bits** (8N2) to keep 11 bits. Many devices are set to 8N1 in practice: then all devices on the bus must match |
| Addresses | **1-247** servers (slaves); **0 = broadcast** (write functions only, no reply); 248-255 reserved |
| Frame | Address (1 byte) + function (1) + data (0-252) + CRC (2, low byte first); maximum RTU frame **256 bytes** |
| Frame gap | Silence of at least **3.5 character times (t3.5)** between frames |
| Inside a frame | Gaps longer than **1.5 character times (t1.5)** make the frame invalid |
| Above 19200 baud | Fixed values: **t1.5 = 750 us, t3.5 = 1.75 ms** |
| CRC | CRC-16/MODBUS: polynomial 0xA001 (reflected 0x8005), initial 0xFFFF, low byte sent first; check value of `"123456789"` = 0x4B37 |
| ASCII mode | `:` start, LRC, CR LF end; 7-bit characters; rarely used today |
| One master | Only one client (master) per serial bus; it asks, one server answers |

`python scripts/modbus_tool.py --timing --baud 9600 --parity E` prints character time, t1.5,
t3.5 and frame times.

## 4. Modbus application protocol: function codes, limits, exceptions

| Code | Function | Data | Limit per request |
|---|---|---|---|
| 01 (0x01) | Read coils | Bits, read/write | 1-2000 coils |
| 02 (0x02) | Read discrete inputs | Bits, read only | 1-2000 inputs |
| 03 (0x03) | Read holding registers | 16-bit, read/write | 1-125 registers |
| 04 (0x04) | Read input registers | 16-bit, read only | 1-125 registers |
| 05 (0x05) | Write single coil | Value 0xFF00 = ON, 0x0000 = OFF (other values: exception 03) | 1 |
| 06 (0x06) | Write single register | | 1 |
| 15 (0x0F) | Write multiple coils | | 1-1968 coils |
| 16 (0x10) | Write multiple registers | | 1-123 registers |
| 23 (0x17) | Read/write multiple registers | | read 1-125, write 1-121 |
| 43/14 (0x2B/0x0E) | Read device identification | Vendor, product code, version | |
| 08 (0x08) | Diagnostics (serial line only) | Echo, counters | |

**Exception response**: function code + 0x80, then one exception code:

| Code | Name | When to send it |
|---|---|---|
| 01 | Illegal function | Function code not supported |
| 02 | Illegal data address | Start address or start + quantity outside the map |
| 03 | Illegal data value | Quantity out of limits, byte count wrong, coil value not 0xFF00 / 0x0000, value out of range |
| 04 | Server device failure | Unrecoverable error while executing (e.g. flash write failed) |
| 05 | Acknowledge | Long operation accepted, poll later |
| 06 | Server device busy | Busy with a long command; client retries later |
| 0A | Gateway path unavailable | Gateway: no route to the target |
| 0B | Gateway target failed to respond | Gateway: target did not answer |

Checking order recommended by the specification: function supported -> quantity valid ->
address range valid -> execute.

## 5. Modbus data: addresses, types, word order

- **Wire addresses are 0-based**: "holding register 40001" in PLC / documentation notation is
  address **0** in the frame. Show both in the register map to prevent the classic off-by-one.

| Notation | Table | Wire function | First wire address |
|---|---|---|---|
| 0xxxx (00001) | Coils | 01, 05, 15 | 0 |
| 1xxxx (10001) | Discrete inputs | 02 | 0 |
| 3xxxx (30001) | Input registers | 04 | 0 |
| 4xxxx (40001) | Holding registers | 03, 06, 16 | 0 |

- Registers are 16-bit, sent **big-endian** (high byte first).
- 32-bit values (int32, float32) use two registers; the **word order is not defined by the
  standard**. Document it as `ABCD` (high word first, most common) or `CDAB` (low word first),
  and prefer offering both or a setting.
- Scaled integers are simpler than floats for many PLCs: `pressure_bar_x100` (523 = 5.23 bar).
  Write the scaling in the register map.
- Strings: two characters per register, high byte first, padded with 0x00 or spaces (document it).

## 6. Modbus TCP

- TCP port **502**. Frame = **MBAP header** (7 bytes) + PDU (function + data), no CRC (TCP checks it).
- MBAP: transaction id (2 bytes, copied into the reply), protocol id (2, always 0), length
  (2, bytes that follow: unit id + PDU), unit id (1).
- Unit id: 0xFF or 0 for a device addressed by IP; the serial address when talking through a
  TCP-to-RTU gateway.
- Maximum PDU 253 bytes, as for RTU. Several requests can be in flight; match by transaction id.
- Limit and time out idle connections; a device should accept a new connection when the old one
  is half-open (client rebooted).

## 7. CAN (ISO 11898) and CANopen

| Item | Rule / value |
|---|---|
| Topology | Line with **120 ohm at both ends** (60 ohm measured between CAN_H and CAN_L, power off) |
| Bit rates | 125 k, 250 k, 500 k, 1 Mbit/s typical; CAN FD data phase up to 5-8 Mbit/s |
| Length | Roughly 40 m at 1 Mbit/s, 100 m at 500 k, 250 m at 250 k, 500 m at 125 k (depends on transceivers and cable) |
| Sample point | Around **87.5 %** of the bit (CANopen / CiA recommendation); all nodes should match |
| Identifiers | 11-bit (standard) or 29-bit (extended; J1939 uses 29-bit) |
| Error handling | Error counters; **bus-off** after too many errors: firmware must detect and recover with a delay |
| Common wire | Connect CAN_GND; shield at one point |
| CANopen | Object dictionary (index / sub-index), SDO for configuration, PDO for fast process data, NMT states, heartbeat for node monitoring |

## 8. Uplink: MQTT and OPC UA

- **MQTT**: client connects to a broker (port 1883 plain, **8883 with TLS**). Topics like
  `site/pumproom1/pump1/status`. QoS 0 (at most once), 1 (at least once: receiver must handle
  duplicates), 2 (exactly once). **Retained** messages for last-known state; **Last Will** to
  publish "offline" when the device disappears; keep-alive interval with ping.
- **Sparkplug B** adds a standard topic namespace and birth / death messages for industrial devices.
- **OPC UA (IEC 62541)**: information model with typed nodes; security modes Sign and
  SignAndEncrypt with certificates; common in SCADA integration of larger systems.
- Always TLS with certificate checking for anything that leaves the site.

## 9. Where to get the documents

- Modbus specifications: modbus.org (free download, "Specifications").
- TIA-485-A: TIA / IHS (paid); transceiver makers' application notes (TI, Analog Devices,
  Maxim) explain the rules clearly for free.
- ISO 11898: iso.org (paid). CiA 301: can-cia.org.
- MQTT: docs.oasis-open.org (free). Sparkplug: eclipse.org (free). OPC UA: opcfoundation.org
  (free for members; parts of IEC 62541 via webstore.iec.ch).
