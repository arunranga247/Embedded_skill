# Wiring, commissioning and fault-finding on site

Contents
1. Wiring drawing
2. Measurements before connecting devices
3. Commissioning checklist
4. Fault-finding order
5. Symptom table
6. CAN quick checks
7. Fault report

---

## 1. Wiring drawing

```
 PLC / master                 Device 2                  Device 3 (last on the line)
 +-----------+   twisted pair  +-----------+  twisted pair  +-----------+
 | A  --------+---------------+--- A -------+--------------+--- A      |
 | B  --------+---------------+--- B -------+--------------+--- B      |
 | COM -------+---------------+--- COM -----+--------------+--- COM    |
 | [120R ON] |    shield ----+--(joined)----+--(joined)---+  [120R ON] |
 | bias ON   |    | earth at ONE point only                  bias OFF   |
 +-----------+    =                                          +-----------+
 Device 2: 120R OFF, bias OFF.  Shield continued through each device, not earthed there.
```

Draw the real site like this, with addresses and terminal numbers, and keep it in the panel.

## 2. Measurements before connecting devices

Power off, all devices connected and terminators set:

| Measure | Expected | If not |
|---|---|---|
| Resistance A to B | **about 60 ohm** (two 120 ohm in parallel) | 120 ohm = one terminator missing; 40 ohm = three fitted; open = cable break |
| A to COM, B to COM | High (kilo-ohms or more) | Low = short to common or damaged transceiver |
| A to shield, B to shield | Open | Low = damaged cable or wrong terminal |

Power on, bus idle (no traffic):

| Measure | Expected | If not |
|---|---|---|
| Voltage A to B (transceiver naming) | **+200 mV or more** (fail-safe bias) | Near 0 V: bias missing; negative: A/B swapped or bias on the wrong lines |
| Common-mode: A to COM, B to COM | Between -7 V and +12 V (usually 1-4 V) | Outside: ground difference, COM wire missing |

## 3. Commissioning checklist

```
[ ] Wiring drawing matches the site; every device's address written on it
[ ] Daisy chain only; stubs short; cable type correct
[ ] Terminators ON at the two ends only (60 ohm measured A-B, power off)
[ ] Bias on one node only (>= 200 mV idle, power on)
[ ] COM wire connected to every device; shield earthed at one point
[ ] Every device: same baud, data bits, parity, stop bits; unique address
[ ] Master timeout and retries set; poll list correct
[ ] Every register value checked against a local reading (meter display, gauge)
[ ] Communication loss test: disconnect at the master, outputs go to safe state, alarm shown
[ ] Counters after 1 hour: CRC errors ______  timeouts ______  (should be 0 or very low)
[ ] Settings and counters recorded in the commissioning report
```

## 4. Fault-finding order

Work from the bottom up; stop when the fault is found.

1. **Power and LEDs**: every device powered and running.
2. **Wiring**: measurements of section 2. Swap A/B at one device if its LED never shows traffic.
3. **Settings**: address, baud, parity, stop bits on both ends (8E1 vs 8N1 is the classic).
4. **Traffic**: does the device see requests (RX LED / counter)? Does it reply (TX LED)?
   A USB-RS485 adapter on the bus with a monitor tool shows both.
5. **Frame content**: capture and decode (`python scripts/modbus_tool.py --decode "<hex>"`):
   right address? right function? CRC OK? exception code?
6. **Timing**: timeout too short, reply too fast for the master, gaps inside frames
   (USB adapters and some PLC serial cards add gaps).
7. **Data meaning**: off-by-one register (40001 vs 0), word order (ABCD / CDAB), scaling, signed
   vs unsigned.

## 5. Symptom table

| Symptom | Likely causes | Check |
|---|---|---|
| No reply from any device | A/B swapped at master; wrong port / adapter; DE not switching; wrong baud / parity | Idle voltage; scope on A-B during a request; adapter loopback |
| No reply from one device | Wrong address or settings; A/B swapped at that device; its terminator / bias wrong; broken branch | Device display; swap A/B there; measure at its terminals |
| Exception 02 | Register address outside the map; off-by-one (40001 vs 0) | Register map; try address minus 1 |
| Exception 03 | Quantity over limit (> 125 registers); value out of range | Split the read; check ranges |
| Exception 01 | Function not supported (e.g. reading input registers with 03) | Use the function the device documents |
| CRC errors now and then | Missing terminator, reflections, noise near VFDs / contactors, no COM wire, shield earthed at both ends | 60 ohm check; route away from power cables; COM wire; scope the signal |
| Works short cable, fails long | Baud too high for the length, no termination, too many unit loads | Lower baud; `rs485_calc.py` |
| Timeouts on the first request after idle | Master's DE / echo problem; device sleeping | Turnaround delay; device wake-up |
| Last byte of the reply corrupted | DE released on "buffer empty" instead of "transmission complete" | Firmware fix (`firmware.md` section 5) |
| Values look wrong but no errors | Word order, scaling, signed values, wrong register | Compare with the device display; register map |
| Bus stops when one device is powered off | Device loads the bus unpowered (non-fail-safe transceiver) or holds DE on | Disconnect devices one by one |
| Damage after a storm | Surge on cables between buildings | Isolated transceivers, surge protection, earthing |

## 6. CAN quick checks

| Check | Expected |
|---|---|
| CAN_H to CAN_L resistance, power off | about 60 ohm |
| Idle voltages, power on | CAN_H and CAN_L both about 2.5 V |
| Dominant bit | CAN_H about 3.5 V, CAN_L about 1.5 V |
| Error frames / bus-off | Wrong bit rate or sample point on one node, missing termination, one node without power on its transceiver |

## 7. Fault report

```
Site / link:   Pump room 1, RS-485 line 2 (PLC + 3 devices)
Problem:       Device 3 timeouts about 10 times per hour
Measurements:  A-B 120 ohm (power off); idle A-B +0.9 V; scope shows ringing on edges
Cause:         Terminator at device 3 (end of line) not switched on
Fix:           JP3 set to ON; A-B now 60 ohm
Checked:       0 timeouts and 0 CRC errors in 2 hours; values match local display
```
