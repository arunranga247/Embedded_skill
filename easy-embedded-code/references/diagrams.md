# Drawing guide (plain-text diagrams)

Plain-text drawings work in code comments, editors, Git diffs, terminals and Markdown, with no
tools. Draw them so a technician can match the drawing to the real board and to the code.

Contents
1. Rules that keep drawings readable
2. Block diagram
3. Wiring / pin map
4. State machine
5. Flowchart (step sequence)
6. Timing / sequence (communication)
7. Bus layout (RS-485 / I2C)
8. Optional Mermaid versions for Markdown docs

---

## 1. Rules

- Use only `+ - | > < v ^ = .` and letters, so it looks the same in every font and editor.
- Keep it under 90 characters wide so it fits in a code comment without wrapping.
- Use the same names as the code: if the code says `PUMP_STATE_STARTING`, the box says `STARTING`.
- Label every arrow with what causes it (an event, a condition, a timeout name from settings.h).
- One idea per drawing. Two small drawings are easier than one big one.
- Mark new or dangerous parts in words: `(NEW)`, `(DANGER: 230 V)`.
- When code changes, update the drawing in the same change. A wrong drawing misleads people.

## 2. Block diagram

Shows the MCU in the middle and everything connected, with signal type on each line.

```
                     +--------------------------+
 Fire panel FIRE ----| DI1                      |
 (dry contact)       |                          |---- DO1 --> Relay --> Test valve V1
 Pump running  ------| DI2        MCU           |                       (DANGER: opens
 (dry contact)       |      (STM32F103)         |                        fire line)
 Pressure 4-20 mA ---| AI1                      |
 sensor PT1          |                          |---- UART --> 4G modem --> Cloud
                     |                          |
 Tank level  <-------| RS-485 (Modbus RTU)      |---- LED  --> Status LED
 Diesel rod  <-------|                          |
                     +--------------------------+
                          ^
                          | 24 V DC from panel supply, 3.3 V regulator on board
```

## 3. Wiring / pin map

Always as a table (it is easy to check against the board), plus a small drawing for anything
that needs extra parts (resistors, relays, opto-isolators).

```
| Pin  | Connected to          | Dir | Signal       | Active | Note                 |
|------|-----------------------|-----|--------------|--------|----------------------|
| PA0  | Pressure sensor PT1   | AI  | 4-20 mA      |   -    | 250 ohm to GND = 1-5 V |
| PB3  | Relay K1 (valve V1)   | DO  | 3.3 V logic  | HIGH   | via ULN2003 driver   |
| PB4  | Fire panel FIRE       | DI  | dry contact  | LOW    | internal pull-up     |
```

```
 4-20 mA sensor input on PA0:

   +24 V ----[ sensor ]----+---- PA0 (ADC)
                           |
                         [250 ohm]      4 mA -> 1.0 V  (0 bar)
                           |            20 mA -> 5.0 V (16 bar)  HARDWARE: use a
                          GND                          divider if the ADC is 3.3 V max
```

## 4. State machine

Boxes are states, arrows are transitions with their cause. Put the start state at top-left.

```
   power on
      |
      v
  +--------+  test time reached   +-----------+  pressure < start level  +----------+
  |  IDLE  | -------------------> | DROPPING  | -----------------------> | WAITING  |
  +--------+   and pre-checks OK  | (valve    |                          | FOR PUMP |
      ^                           |  open)    |                          +----------+
      |                           +-----------+                            |      |
      |                                 |  pressure did not drop in        | pump |  no pump in
      |                                 |  DROP_TIMEOUT_MS                 | ran  |  START_TIMEOUT_MS
      |                                 v                                  v      v
      |   result saved            +-----------+                      +------+ +------+
      +-------------------------- |  RESULT   | <------------------- | PASS | | FAIL |
                                  +-----------+                      +------+ +------+

   From ANY state: fire alarm -> close valve -> IDLE   (DANGER: checked first every loop)
```

Tip: write "From ANY state" rules under the drawing instead of drawing many arrows.

## 5. Flowchart (step sequence)

```
   START
     |
     v
  [ Read all inputs ]
     |
     v
  < Fire alarm? > --yes--> [ Close valves ] --> [ Log "aborted: fire" ] --> END
     | no
     v
  < Pre-checks OK? > --no--> [ Log reason ] --> END
     | yes
     v
  [ Open valve V1 ]
     |
     v
  [ Wait for pressure < 6.5 bar (max 2 min) ]
     |
     v
  ...
```

`[ ]` = action, `< ? >` = decision with `yes` / `no` labels.

## 6. Timing / sequence (communication)

```
   MCU                          Modbus device (address 1)
    |                                 |
    |--- read register 0x0000 x2 ---->|
    |                                 |   (device answers within 100 ms)
    |<-------- 2 values + CRC --------|
    |                                 |
    |  no answer after MODBUS_TIMEOUT_MS (200 ms): retry once, then
    |  ERROR_TANK_SENSOR_NO_REPLY
```

For signals over time:

```
 Valve V1   ____|‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾|________________
 Pressure   ‾‾‾‾‾‾\_____________/‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾
 Jockey run ________|‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾|_______
                t0  t1          t2        t3
   t0 valve opens, t1 jockey starts (must be < 10 s after 6.5 bar), t2 valve closes,
   t3 jockey stops at 7.0 bar.
```

If `‾` does not show correctly in the user's editor, use `-` for high and `_` for low.

## 7. Bus layout (RS-485 / I2C)

```
  MCU RS-485 A/B
     |
    [120 ohm]  <- terminator at this end of the cable
     |
     +---- Address 1: Water tank level  (9600 8N1)
     |
     +---- Address 2: Diesel level rod  (9600 8N1)
     |
     +---- Address 3: 8-input module    (9600 8N1)
     |
    [120 ohm]  <- terminator at the far end (only the two ends, not every device)
```

## 8. Optional Mermaid (Markdown docs only)

Mermaid renders as a picture on GitHub, GitLab and many Markdown viewers. Use it in `docs/`
in addition to (not instead of) the plain-text drawing, because code comments cannot show it.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> STARTING: pump_request_start()
    STARTING --> RUNNING: running signal ON
    STARTING --> FAULT: no signal in PUMP_MAIN_START_TIMEOUT_MS
    RUNNING --> FAULT: running signal lost
    FAULT --> IDLE: technician reset
```

```mermaid
flowchart LR
    PT1[Pressure sensor 4-20 mA] --> MCU
    FIRE[Fire panel FIRE contact] --> MCU
    MCU --> K1[Relay K1] --> V1[Test valve V1]
    MCU --> MODEM[4G modem] --> CLOUD[Cloud]
```
