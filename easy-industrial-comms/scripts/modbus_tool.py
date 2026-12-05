#!/usr/bin/env python3
"""
Modbus RTU helper: build frames, decode captured frames, calculate timing.
Follows the Modbus Application Protocol V1.1b3 and Modbus over Serial Line V1.02 specifications.

Examples:
    python modbus_tool.py --build --addr 1 --fc 3 --start 0 --count 10
    python modbus_tool.py --build --addr 1 --fc 6 --start 10 --values 250
    python modbus_tool.py --build --addr 2 --fc 16 --start 10 --values 250 300
    python modbus_tool.py --build --addr 1 --fc 5 --start 3 --values 1        (coil ON)
    python modbus_tool.py --decode "01 03 00 00 00 0A C5 CD"
    python modbus_tool.py --timing --baud 9600 --parity E --registers 10
    python modbus_tool.py --exception 2

Addresses are wire addresses (0-based): PLC register 40001 = --start 0.
Standard library only.
"""

import argparse
import sys

FUNCTIONS = {
    0x01: "Read coils", 0x02: "Read discrete inputs", 0x03: "Read holding registers",
    0x04: "Read input registers", 0x05: "Write single coil", 0x06: "Write single register",
    0x0F: "Write multiple coils", 0x10: "Write multiple registers",
    0x17: "Read/write multiple registers", 0x2B: "Encapsulated interface (device identification)",
    0x08: "Diagnostics",
}
EXCEPTIONS = {
    0x01: ("Illegal function", "The device does not support this function code."),
    0x02: ("Illegal data address", "Start address or start + quantity is outside the device's map. "
           "Check the register map and the 0-based offset (40001 = address 0)."),
    0x03: ("Illegal data value", "Quantity out of limits (e.g. more than 125 registers), wrong byte "
           "count, coil value not 0xFF00/0x0000, or value outside the allowed range."),
    0x04: ("Server device failure", "The device failed while executing the request."),
    0x05: ("Acknowledge", "Long command accepted; poll later for the result."),
    0x06: ("Server device busy", "The device is busy with a long command; retry later."),
    0x08: ("Memory parity error", "File record access found a memory parity error."),
    0x0A: ("Gateway path unavailable", "The gateway has no path to the target device."),
    0x0B: ("Gateway target failed to respond", "The device behind the gateway did not answer."),
}
LIMITS = {0x01: 2000, 0x02: 2000, 0x03: 125, 0x04: 125, 0x0F: 1968, 0x10: 123}


def crc16(data):
    """CRC-16/MODBUS (poly 0xA001 reflected, init 0xFFFF). Sent low byte first."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def with_crc(frame):
    c = crc16(frame)
    return bytes(frame) + bytes([c & 0xFF, c >> 8])


def hexs(data):
    return " ".join(f"{b:02X}" for b in data)


def u16(hi, lo):
    return (hi << 8) | lo


# ---------------------------------------------------------------------------
def build(addr, fc, start, count, values):
    if not 0 <= addr <= 247:
        raise ValueError("address must be 0 (broadcast) or 1-247")
    if not 0 <= start <= 0xFFFF:
        raise ValueError("start address must be 0-65535 (0-based wire address)")
    f = bytearray([addr, fc])
    if fc in (0x01, 0x02, 0x03, 0x04):
        if not 1 <= count <= LIMITS[fc]:
            raise ValueError(f"count must be 1-{LIMITS[fc]} for function {fc:02X}")
        if addr == 0:
            raise ValueError("broadcast (address 0) is only for write functions")
        f += bytes([start >> 8, start & 0xFF, count >> 8, count & 0xFF])
    elif fc == 0x05:
        if len(values) != 1:
            raise ValueError("function 05 needs one value: 1 (ON) or 0 (OFF)")
        v = 0xFF00 if values[0] else 0x0000
        f += bytes([start >> 8, start & 0xFF, v >> 8, v & 0xFF])
    elif fc == 0x06:
        if len(values) != 1:
            raise ValueError("function 06 needs exactly one value")
        v = values[0] & 0xFFFF
        f += bytes([start >> 8, start & 0xFF, v >> 8, v & 0xFF])
    elif fc == 0x0F:
        n = len(values)
        if not 1 <= n <= LIMITS[fc]:
            raise ValueError(f"function 0F needs 1-{LIMITS[fc]} coil values (0/1)")
        packed = bytearray((n + 7) // 8)
        for i, v in enumerate(values):
            if v:
                packed[i // 8] |= 1 << (i % 8)          # first coil = lowest bit
        f += bytes([start >> 8, start & 0xFF, n >> 8, n & 0xFF, len(packed)]) + packed
    elif fc == 0x10:
        n = len(values)
        if not 1 <= n <= LIMITS[fc]:
            raise ValueError(f"function 10 needs 1-{LIMITS[fc]} register values")
        f += bytes([start >> 8, start & 0xFF, n >> 8, n & 0xFF, 2 * n])
        for v in values:
            f += bytes([(v >> 8) & 0xFF, v & 0xFF])
    else:
        raise ValueError("build supports functions 01, 02, 03, 04, 05, 06, 0F (15), 10 (16)")
    return with_crc(f)


# ---------------------------------------------------------------------------
def decode(data):
    out = []
    if len(data) < 4:
        return [f"Only {len(data)} bytes: a Modbus RTU frame has at least 4 (address, function, CRC)."], False
    body, crc_rx = data[:-2], data[-2] | (data[-1] << 8)
    crc_ok = crc16(body) == crc_rx
    addr, fc = data[0], data[1]
    out.append(f"Frame    : {hexs(data)}  ({len(data)} bytes)")
    out.append(f"Address  : {addr}" + ("  (broadcast: no reply expected)" if addr == 0 else ""))
    out.append(f"CRC      : {data[-2]:02X} {data[-1]:02X} -> " +
               ("OK" if crc_ok else f"WRONG (expected {crc16(body) & 0xFF:02X} {crc16(body) >> 8:02X})"))
    if fc & 0x80:
        code = data[2] if len(data) >= 5 else None
        name, why = EXCEPTIONS.get(code, ("Unknown exception", "Not defined in the specification."))
        out.append(f"Function : {fc:02X} = exception reply to {fc & 0x7F:02X} "
                   f"({FUNCTIONS.get(fc & 0x7F, 'unknown')})")
        out.append(f"Exception: {code:02X} {name}. {why}" if code is not None else "Exception: missing code")
        return out, crc_ok
    out.append(f"Function : {fc:02X} {FUNCTIONS.get(fc, '(not a standard public function)')}")
    p = body[2:]

    if fc in (0x01, 0x02, 0x03, 0x04) and len(p) == 4:
        start, qty = u16(p[0], p[1]), u16(p[2], p[3])
        out.append(f"Request  : start address {start} (PLC no. {plc_no(fc, start)}), quantity {qty}")
        if not 1 <= qty <= LIMITS[fc]:
            out.append(f"WARNING  : quantity {qty} is outside 1-{LIMITS[fc]}: the device should answer exception 03")
        if fc in (0x01, 0x02) and p[0] == 3:
            bits = [(p[1 + i // 8] >> (i % 8)) & 1 for i in range(24)]
            out.append(f"   (or, if this is a reply: 3 data bytes, bits {''.join(map(str, bits))})")
    elif fc in (0x03, 0x04) and len(p) >= 1 and p[0] == len(p) - 1:
        regs = [u16(p[1 + 2 * i], p[2 + 2 * i]) for i in range(p[0] // 2)]
        out.append(f"Response : {len(regs)} register(s)")
        for i, r in enumerate(regs):
            signed = r - 0x10000 if r & 0x8000 else r
            out.append(f"   [{i}] 0x{r:04X}  unsigned {r}  signed {signed}")
        if len(regs) >= 2:
            out.append("   32-bit pairs: high word first (ABCD) / low word first (CDAB):")
            for i in range(0, len(regs) - 1, 2):
                abcd = (regs[i] << 16) | regs[i + 1]
                cdab = (regs[i + 1] << 16) | regs[i]
                out.append(f"   [{i},{i + 1}] ABCD {abcd}   CDAB {cdab}")
    elif fc in (0x01, 0x02) and len(p) >= 1 and p[0] == len(p) - 1:
        bits = [(p[1 + i // 8] >> (i % 8)) & 1 for i in range(p[0] * 8)]
        out.append(f"Response : bits (first = lowest bit of first byte): {''.join(map(str, bits))}")
    elif fc in (0x05, 0x06) and len(p) == 4:
        a, v = u16(p[0], p[1]), u16(p[2], p[3])
        if fc == 0x05:
            state = {0xFF00: "ON", 0x0000: "OFF"}.get(v, f"INVALID 0x{v:04X} (must be FF00 or 0000)")
            out.append(f"Request / echo reply: coil {a} -> {state}")
        else:
            out.append(f"Request / echo reply: register {a} (PLC no. {plc_no(fc, a)}) <- {v} (0x{v:04X})")
    elif fc in (0x0F, 0x10) and len(p) >= 5 and p[4] == len(p) - 5:
        a, n = u16(p[0], p[1]), u16(p[2], p[3])
        out.append(f"Request  : write {n} {'coil(s)' if fc == 0x0F else 'register(s)'} from address {a}")
        if fc == 0x10:
            vals = [u16(p[5 + 2 * i], p[6 + 2 * i]) for i in range(p[4] // 2)]
            out.append(f"   values: {vals}")
            if len(vals) != n:
                out.append(f"WARNING  : quantity {n} but {len(vals)} values")
    elif fc in (0x0F, 0x10) and len(p) == 4:
        out.append(f"Response : wrote {u16(p[2], p[3])} item(s) from address {u16(p[0], p[1])}")
    else:
        out.append(f"Data     : {hexs(p)}")
    return out, crc_ok


def plc_no(fc, addr):
    base = {0x01: 1, 0x05: 1, 0x0F: 1, 0x02: 10001, 0x04: 30001, 0x03: 40001, 0x06: 40001, 0x10: 40001}.get(fc)
    return base + addr if base and addr <= 9998 else "-"


# ---------------------------------------------------------------------------
def timing(baud, parity, stop, registers):
    bits = 1 + 8 + (0 if parity == "N" else 1) + stop
    char_s = bits / baud
    if baud > 19200:
        t15, t35 = 750e-6, 1.75e-3
    else:
        t15, t35 = 1.5 * char_s, 3.5 * char_s
    req = 8
    rsp = 5 + 2 * registers
    cycle = (req + rsp) * char_s + 2 * t35
    lines = [
        f"{baud} baud, 8{parity}{stop}: {bits} bits per character",
        f"  Character time : {char_s * 1e3:.3f} ms",
        f"  t1.5 (max gap inside a frame): {t15 * 1e3:.3f} ms",
        f"  t3.5 (min gap between frames): {t35 * 1e3:.3f} ms" + ("  (fixed value above 19200 baud)" if baud > 19200 else ""),
        f"  Read {registers} register(s): request {req} bytes = {req * char_s * 1e3:.2f} ms, "
        f"reply {rsp} bytes = {rsp * char_s * 1e3:.2f} ms",
        f"  Shortest poll cycle (zero device processing time): {cycle * 1e3:.2f} ms "
        f"-> at most {1 / cycle:.0f} polls per second",
        "  Add the device's response time (often 5-50 ms) for a realistic cycle and timeout.",
    ]
    if bits != 11:
        lines.append("  NOTE: the specification uses 11-bit characters (8E1, 8O1 or 8N2); 8N1 works "
                     "only if every device on the bus uses it.")
    return lines


def main():
    p = argparse.ArgumentParser(description="Modbus RTU frames, decoding and timing.")
    p.add_argument("--build", action="store_true")
    p.add_argument("--decode", metavar="HEX", help='frame bytes in hex, e.g. "01 03 00 00 00 0A C5 CD"')
    p.add_argument("--timing", action="store_true")
    p.add_argument("--exception", type=lambda s: int(s, 0), metavar="CODE")
    p.add_argument("--addr", type=int, default=1)
    p.add_argument("--fc", type=lambda s: int(s, 0), help="function code: 3, 0x10 ...")
    p.add_argument("--start", type=int, default=0, help="0-based wire address")
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--values", type=lambda s: int(s, 0), nargs="*", default=[])
    p.add_argument("--baud", type=int, default=19200)
    p.add_argument("--parity", choices=["E", "O", "N"], default="E")
    p.add_argument("--stop", type=int, choices=[1, 2], help="stop bits (default 1, or 2 for parity N)")
    p.add_argument("--registers", type=int, default=10, help="registers per read for --timing")
    a = p.parse_args()

    try:
        if a.build:
            if a.fc is None:
                print("--build needs --fc")
                return 2
            frame = build(a.addr, a.fc, a.start, a.count, a.values)
            print(hexs(frame))
            return 0
        if a.decode:
            try:
                data = bytes.fromhex(a.decode.replace("0x", "").replace(",", " "))
            except ValueError:
                print("Cannot read the hex bytes.")
                return 2
            lines, ok = decode(data)
            print("\n".join(lines))
            return 0 if ok else 1
        if a.timing:
            stop = a.stop or (2 if a.parity == "N" else 1)
            print("\n".join(timing(a.baud, a.parity, stop, a.registers)))
            return 0
        if a.exception is not None:
            name, why = EXCEPTIONS.get(a.exception, ("Unknown", "Not defined in the specification."))
            print(f"Exception {a.exception:02X}: {name}. {why}")
            return 0
    except ValueError as e:
        print("Error:", e)
        return 2
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
