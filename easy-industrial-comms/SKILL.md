---
name: easy-industrial-comms
description: Design, implement, document, test and troubleshoot industrial field communication the way experienced automation and firmware engineers do, following the published standards - TIA/EIA-485-A (RS-485 wiring, termination, biasing, unit loads), Modbus Application Protocol and Modbus over Serial Line specifications (RTU timing, CRC, function codes, exception codes, register maps), Modbus TCP (MBAP), ISO 11898 CAN / CAN FD and CANopen (CiA 301), MQTT (OASIS / ISO/IEC 20922) and OPC UA (IEC 62541) for the uplink. Produces simple, readable firmware (state machines, non-blocking timing), a register map document, wiring drawings and a commissioning checklist that a technician can follow. Use this skill whenever the user mentions RS-485, RS-422, Modbus, Modbus RTU, Modbus TCP, register map, holding register, coil, slave / master / client / server address, baud rate and parity, CAN bus, CANopen, J1939, MQTT topics, a PLC / HMI / SCADA / BMS / energy meter / VFD connection, a gateway, or a field bus that gives CRC errors, timeouts or no response, even if they do not say "industrial communication".
---

# Easy Industrial Comms

Field buses fail in boring ways: A and B swapped, two terminators missing, parity different on
one device, a register number off by one, a slave that answers too fast. This skill gets them
right the first time by following the standards, and makes every link **documented,
testable and easy to fault-find** by a technician on site.

Goals, in order:

1. **Safe and robust.** Communication loss never leaves outputs in an unsafe state; every
   wait has a timeout; every frame is checked (CRC, length, address, range).
2. **Standard.** Wiring per TIA/EIA-485-A, protocols exactly per their specifications, so any
   PLC, SCADA or meter from any maker talks to the device.
3. **Documented.** One interface sheet per link and one register map that is the single source
   of truth for firmware, PLC programmer and installer.
4. **Easy to commission and fix.** Status LEDs and counters, a commissioning checklist, and a
   fault-finding table with multimeter and oscilloscope checks.

Write all code, documents and commit messages as the user's own engineering work: no
assistant, AI or tool names in the deliverables.

## Which reference to read

| Task | Read |
|---|---|
| Which standard says what; RS-485 electrical rules; Modbus, CAN, MQTT, OPC UA key facts and limits | `references/standards.md` |
| Writing firmware: Modbus RTU slave / master, timing, CRC, driver enable, register map, Modbus TCP, CAN, MQTT uplink | `references/firmware.md` |
| Wiring, commissioning, test tools, and fault-finding on site | `references/troubleshooting.md` |

Scripts (Python 3, no extra packages):

- `scripts/modbus_tool.py` - build and decode Modbus RTU frames with CRC, explain exception
  codes, and calculate RTU timing (character time, t1.5, t3.5, frame time, polling rate).
- `scripts/rs485_calc.py` - RS-485 bus check: unit loads, termination, fail-safe bias voltage,
  cable length for the baud rate, and stub length.

---

## Workflow

### Step 1: Interface sheet for every link

Before code or wiring, fill one table per link (`docs/interfaces/<link>.md`):

| Item | Example |
|---|---|
| Physical layer | RS-485 2-wire half duplex, isolated, 120 ohm terminator on jumper JP3 |
| Protocol and role | Modbus RTU, this device = **server (slave)**, address 1-247 set by DIP switch |
| Settings | 19200 baud, 8 data bits, even parity, 1 stop bit (8E1), Modbus default |
| Other devices | PLC (client), 2 energy meters (servers 2 and 3) |
| Cable | Shielded twisted pair + common wire, 120 ohm, max 400 m, daisy chain |
| Timing | Response within 50 ms; client timeout 500 ms, 2 retries |
| On loss of communication | After 5 s without valid frame: outputs to safe state, COMM FAULT LED |
| Data | Register map `docs/register_map.md` |

Unknown values: write `ASSUMPTION:` and ask the user (address range, baud rate and parity of the
other devices are the usual unknowns).

### Step 2: Physical layer by the standard

Daisy chain (no star), terminator at the **two ends only**, fail-safe bias on one node, common
(0 V) wire, shield earthed at one point, isolation for long cables or different supplies,
surge protection where cables leave the building. Rules and numbers: `references/standards.md`
section 2; check with `scripts/rs485_calc.py`.

### Step 3: Register map (single source of truth)

One table, used by firmware, PLC programmer and installer: address (0-based on the wire, and
the 4xxxx / 3xxxx "PLC number" next to it), name, type, unit and scaling, range, read/write,
default, and what happens on an out-of-range write. Template in `references/firmware.md`
section 6. Never change a published address; add new ones at the end.

### Step 4: Firmware by the specification

- Receive and transmit with interrupts or DMA into a buffer; parse in normal code
  (state machine), never in the interrupt.
- RTU frame end by silence (t3.5) using a timer or the UART idle-line detection; CRC-16 checked
  before anything else.
- Answer only frames for this address (broadcast address 0: act, never answer).
- Every function code: check quantity limits and address range; answer with the correct
  **exception code** instead of silence for wrong requests.
- Driver enable (DE) on before sending, off only after the **last stop bit** has left
  (transmission-complete flag, not "buffer empty").
- Client (master) side: one request at a time, timeout, limited retries, mark the device offline
  and keep polling the others.
Code patterns: `references/firmware.md`.

### Step 5: Safe behaviour on communication loss

Decide and document what each output does when the link is lost (hold, safe state, local
control). Use a communication watchdog (time since last valid frame). Show the state on an LED
and in a status register.

### Step 6: Test

- Host unit tests: CRC (check value `0x4B37` for `"123456789"`), frame parser with valid,
  short, long, wrong-CRC and random frames, every exception path.
- Bench test with a PC tool (modpoll, mbpoll, QModMaster, pymodbus) and a USB-RS485 adapter:
  every register, every function code, limits, broadcast, wrong address.
- Fault tests: unplug, swap A/B, wrong parity, noise, bus with 32 devices or a long cable.
- Use `scripts/modbus_tool.py --decode` to check captured frames.

### Step 7: Commission and hand over

Commissioning checklist and fault-finding table in `references/troubleshooting.md`: measure
the bus before connecting devices, check addresses and settings on every device, record
communication counters after one hour.

---

## When a bus does not work

Do not change firmware first. Follow `references/troubleshooting.md` section 4 in order:
power and wiring (A/B, common, termination), settings (address, baud, parity, stop bits),
then traffic (is a request seen? is there a reply? CRC errors?), then timing, then data
(register offset, word order, scaling). Report as: Problem, Measurements, Cause, Fix, Checked.

## Explaining to a non-expert

- RS-485 is like a party line telephone: only one may talk at a time, everyone hears it, and the
  line needs a "full stop" (terminator) at both far ends so the voice does not echo.
- Modbus is a question and answer: the PLC asks "device 3, give me 2 numbers from shelf 100",
  the device answers with the numbers or with a reason it cannot.
- Show them the register map and the LED meanings; that is what they need on site.

## Final checklist

- [ ] Interface sheet for every link; settings match on every device; assumptions listed.
- [ ] Daisy chain, terminators at the two ends only, fail-safe bias on one node, common wire,
      shield earthed at one point, isolation / surge protection where needed.
- [ ] Register map is the single source; 0-based wire address and PLC number both shown;
      units, scaling, word order and ranges documented.
- [ ] Frame end by t3.5 / idle line; CRC first; limits and exception codes per specification.
- [ ] DE released on transmission complete; turnaround delay respected.
- [ ] Every wait has a timeout; retries limited; communication-loss behaviour safe and documented.
- [ ] Unit tests for CRC and parser; bench test with a PC tool; fault tests done.
- [ ] Status LED and error counters; commissioning checklist filled; no AI names in any file.
