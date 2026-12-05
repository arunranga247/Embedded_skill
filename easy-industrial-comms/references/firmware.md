# Firmware patterns: Modbus RTU, Modbus TCP, CAN, MQTT

Simple, readable code that follows the specifications. All examples are plain C; the same
structure works in C++ and MicroPython.

Contents
1. Layers
2. Receiving a frame: interrupt, buffer, t3.5
3. CRC-16/MODBUS
4. Server (slave) request handling
5. Sending: driver enable and turnaround
6. Register map: document and table in code
7. Client (master) polling
8. Communication watchdog and counters
9. Modbus TCP server notes
10. CAN notes
11. MQTT uplink notes
12. Tests

---

## 1. Layers

```
 +---------------------------------------------+
 | app: register map <-> device values         |  what each register means
 +---------------------------------------------+
 | modbus: frame check, function codes, replies |  per the specification, testable on PC
 +---------------------------------------------+
 | serial port: rx buffer, t3.5, tx with DE     |  interrupts / DMA, chip specific
 +---------------------------------------------+
```

The `modbus` layer gets a complete frame (bytes + length) and returns a reply frame; it knows
nothing about UARTs. That makes it fully testable on a PC.

## 2. Receiving a frame: interrupt, buffer, t3.5

```c
/* serial_port.c - chip specific. Interrupt only stores bytes and restarts the silence timer. */
#define RX_MAX 256u                       /* largest RTU frame (specification) */

static volatile uint8_t  rx_buf[RX_MAX];
static volatile uint16_t rx_len;
static volatile bool     rx_overflow;
static volatile bool     frame_ready;

void uart_rx_isr(uint8_t byte)            /* called from the UART receive interrupt */
{
    if (frame_ready) { return; }          /* previous frame not handled yet: drop (counted later) */
    if (rx_len < RX_MAX) { rx_buf[rx_len++] = byte; } else { rx_overflow = true; }
    silence_timer_restart_t35();          /* one-shot timer, t3.5 (see modbus_tool.py --timing) */
}

void silence_timer_isr(void)              /* t3.5 elapsed with no new byte: frame complete */
{
    if (rx_len > 0u) { frame_ready = true; }
}
```

- Many MCUs have a UART **receiver timeout** or **idle line** interrupt; set it to 3.5
  characters (or the fixed 1.75 ms above 19200 baud) instead of a separate timer.
- t1.5 checking (gaps inside a frame) is optional in practice; the CRC catches broken frames.
- Ignore received bytes while transmitting (half duplex echo), or disable the receiver during TX.

## 3. CRC-16/MODBUS

```c
/* Polynomial 0xA001 (reflected), start 0xFFFF. Check value: "123456789" -> 0x4B37.
   The low byte is sent first: frame[n] = crc & 0xFF, frame[n+1] = crc >> 8. */
uint16_t crc16_modbus(const uint8_t *data, uint16_t len)
{
    uint16_t crc = 0xFFFFu;
    for (uint16_t i = 0u; i < len; i++) {
        crc ^= data[i];
        for (uint8_t bit = 0u; bit < 8u; bit++) {
            crc = (crc & 1u) ? (uint16_t)((crc >> 1) ^ 0xA001u) : (uint16_t)(crc >> 1);
        }
    }
    return crc;
}
```

A 512-byte lookup table version is faster; the bit loop is enough at Modbus speeds on most MCUs.

## 4. Server (slave) request handling

```c
/* modbus.c - testable on a PC. Returns the reply length (0 = do not reply). */
uint16_t modbus_handle(const uint8_t *req, uint16_t len, uint8_t *rep, uint8_t my_addr)
{
    if (len < 4u) { stats.short_frames++; return 0u; }                 /* too short to be valid */
    uint16_t crc_rx = (uint16_t)(req[len - 2u] | (req[len - 1u] << 8));
    if (crc16_modbus(req, len - 2u) != crc_rx) { stats.crc_errors++; return 0u; }   /* never answer bad CRC */

    uint8_t addr = req[0];
    bool broadcast = (addr == 0u);
    if (!broadcast && addr != my_addr) { return 0u; }                   /* not for us */

    uint8_t fc = req[1];
    uint8_t exc = 0u;
    uint16_t n = 0u;                                                    /* reply length before CRC */
    rep[0] = my_addr;
    rep[1] = fc;

    switch (fc) {
    case 0x03: n = read_holding(req, len, rep, &exc); break;
    case 0x04: n = read_input(req, len, rep, &exc); break;
    case 0x06: n = write_single(req, len, rep, &exc); break;
    case 0x10: n = write_multiple(req, len, rep, &exc); break;
    default:   exc = 0x01u; break;                                      /* illegal function */
    }

    if (broadcast) { return 0u; }                                       /* act, but never reply */
    if (exc != 0u) {
        rep[1] = (uint8_t)(fc | 0x80u);
        rep[2] = exc;
        n = 3u;
        stats.exceptions_sent++;
    }
    uint16_t crc = crc16_modbus(rep, n);
    rep[n] = (uint8_t)(crc & 0xFFu);
    rep[n + 1u] = (uint8_t)(crc >> 8);
    return (uint16_t)(n + 2u);
}

/* Function 03: check quantity, then address range, then execute (specification order). */
static uint16_t read_holding(const uint8_t *req, uint16_t len, uint8_t *rep, uint8_t *exc)
{
    if (len != 8u) { *exc = 0x03u; return 0u; }
    uint16_t start = (uint16_t)((req[2] << 8) | req[3]);
    uint16_t qty   = (uint16_t)((req[4] << 8) | req[5]);
    if (qty < 1u || qty > 125u) { *exc = 0x03u; return 0u; }           /* illegal data value */
    if ((uint32_t)start + qty > HOLDING_COUNT) { *exc = 0x02u; return 0u; }  /* illegal address */

    rep[2] = (uint8_t)(qty * 2u);                                       /* byte count */
    for (uint16_t i = 0u; i < qty; i++) {
        uint16_t v = holding_read(start + i);                           /* app layer */
        rep[3u + 2u * i] = (uint8_t)(v >> 8);                           /* big-endian */
        rep[4u + 2u * i] = (uint8_t)(v & 0xFFu);
    }
    return (uint16_t)(3u + 2u * qty);
}
```

- Writes: check every value against the register's range **before** writing any of them; if one
  is out of range, answer exception 03 and change nothing.
- Settings written over Modbus that are saved to flash: save after a short delay (several writes
  arrive in a row) and limit the save rate to protect flash.

## 5. Sending: driver enable and turnaround

```c
void rs485_send(const uint8_t *data, uint16_t len)
{
    rs485_de_on();                 /* enable the driver BEFORE the first bit */
    uart_start_tx(data, len);      /* interrupt or DMA */
}

void uart_tx_complete_isr(void)    /* TC flag: last stop bit has left the shift register */
{
    rs485_de_off();                /* WHY: switching on "buffer empty" cuts the last byte */
}
```

- Use the UART's hardware DE control if the MCU has it (STM32 `DEM`, many others).
- The specification asks servers to wait at least t3.5 after the request before replying; some
  slow clients need extra turnaround delay (make it a setting, default 0-5 ms).
- DE pin pulled down by a resistor so the bus is free while the MCU resets.

## 6. Register map: document and table in code

Document (`docs/register_map.md`):

| Wire address | PLC no. | Name | Type | Unit / scale | Range | Access | Default | Notes |
|---|---|---|---|---|---|---|---|---|
| 0 | 40001 | `PRESSURE` | uint16 | bar x100 | 0-2500 | R | - | 0xFFFF = sensor fault |
| 1 | 40002 | `PUMP_STATE` | uint16 | enum | 0-3 | R | - | 0 idle, 1 starting, 2 running, 3 fault |
| 2-3 | 40003-40004 | `RUN_HOURS` | uint32 (ABCD) | 0.1 h | 0-4e9 | R | - | high word first |
| 10 | 40011 | `PRESSURE_LOW_LIMIT` | uint16 | bar x100 | 50-1000 | R/W | 200 | saved to flash |
| 11 | 40012 | `MODBUS_ADDRESS` | uint16 | - | 1-247 | R/W | 1 | applied after restart |

Code generated from, or kept next to, the same table:

```c
typedef struct {
    uint16_t addr;
    const char *name;
    uint16_t min, max;
    bool writable;
} reg_def_t;

static const reg_def_t HOLDING[] = {
    {  0, "PRESSURE",            0, 2500, false },
    {  1, "PUMP_STATE",          0,    3, false },
    { 10, "PRESSURE_LOW_LIMIT", 50, 1000, true  },   /* CHANGE HERE: limits also in register_map.md */
    { 11, "MODBUS_ADDRESS",      1,  247, true  },
};
```

Rules: never move or reuse a published address; unused addresses in the range read 0 (or give
exception 02, documented); add a `MAP_VERSION` register so clients can check compatibility.

## 7. Client (master) polling

```
   +--> pick next device in the poll list
   |        |
   |    send request, start timeout (e.g. 300-1000 ms)
   |        |
   |    reply OK? --yes--> store values, device.online = true, errors = 0
   |        | no (timeout / CRC / exception)
   |    retries left? --yes--> resend
   |        | no
   |    device.errors++, after N failures: device.online = false (alarm), poll it less often
   |        |
   +--- wait inter-frame gap (>= t3.5), next device
```

- One request on the bus at a time. Never wait in a blocking loop: run this as a state machine
  called from the main loop or a task.
- Offline devices are still polled now and then, so they come back automatically.
- Group registers into one request where the map allows (fewer, larger reads are faster).

## 8. Communication watchdog and counters

- `time_since_valid_frame_ms`: when above the configured limit, set outputs to their documented
  safe state, raise COMM FAULT, and clear it automatically when valid frames return.
- Counters readable over Modbus and in the service menu: frames OK, CRC errors, exceptions sent,
  overruns, timeouts (client). They make site fault-finding fast.
- LED: blink on each valid frame for this device; steady red on comm fault.

## 9. Modbus TCP server notes

- Listen on port 502; allow a small fixed number of connections (e.g. 2-4); close idle ones after
  a timeout; accept a new client when the table is full by closing the oldest idle one.
- Check the MBAP header: protocol id 0, length matches the received bytes, then handle the PDU
  with the same code as RTU (no CRC).
- Copy the transaction id into the reply. Modbus TCP has no security: keep it on a separate
  network or use a VPN / firewall; never expose port 502 to the internet.

## 10. CAN notes

- Configure bit timing for the agreed rate and sample point (about 87.5 %); all nodes must match.
- Use hardware filters to receive only the needed identifiers.
- Handle bus-off: detect, wait (e.g. 100 ms or the CANopen rules), restart, count events.
- CANopen: heartbeat producer (e.g. every 1000 ms) and consumer timeouts; PDO mapping documented
  like a register map; use a tested CANopen stack instead of writing one.

## 11. MQTT uplink notes

- Topic plan written down: `<site>/<device-id>/status`, `.../telemetry`, `.../cmd`, `.../cmd/ack`.
- TLS on port 8883 with server certificate checking; unique credentials per device.
- Last Will `offline` on the status topic (retained); publish `online` (retained) after connecting.
- QoS 1 for alarms and events (with a message id so duplicates can be ignored), QoS 0 for frequent
  telemetry. Buffer data while offline (ring buffer in flash with a limit) and send it when back.
- Commands: validate, act, and publish an acknowledgement with the result; never act on commands
  without authentication.

## 12. Tests

| Test | How |
|---|---|
| CRC | Check value 0x4B37; a captured real frame (decode with `modbus_tool.py --decode`) |
| Parser | Valid frame; wrong CRC (no reply); other address (no reply); broadcast (act, no reply); length 1-3; 256 bytes; random bytes |
| Each function | Minimum and maximum quantity; quantity 0 and limit + 1 (exception 03); last valid address; one past the end (exception 02) |
| Writes | In range; out of range (exception 03, nothing changed); read back |
| Timing | Reply time with a logic analyser; bytes with gaps > t3.5 split frames |
| Bus faults | Disconnect, A/B swapped, wrong parity, 32 devices, longest cable, noise source nearby |
| Comm loss | Stop the client: outputs go to safe state after the configured time; recover on restart |

Bench tools: `mbpoll` / `modpoll` (command line), QModMaster (GUI), `pymodbus` (Python scripts
for automated tests), a USB-RS485 adapter, and a logic analyser with a Modbus decoder.
