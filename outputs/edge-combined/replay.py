"""Replay a control-flow trace on the RocketConfig LCD image."""
import argparse
import json
import logging
import time
from pathlib import Path

LOG = logging.getLogger("rocket-replay")
KINDS = ("branch", "jump", "call", "return")
MASK = (1 << 39) - 1
RESET_BYTE = b"\xf1"
RESET_LENGTH = 10
PAGE_BASE = 0xE8
PHASE_TOGGLE = b"\xee"
LCD_PAGES = ("prediction", "sources", "history", "trainer", "result", "target")


class PhysicalReset(InterruptedError):
    """SW22 cancelled the active replay."""


class PhysicalPhaseToggle(InterruptedError):
    """SW20 requested the other trace version."""


class ResetAwarePort:
    """Read complete replay replies while handling physical button events."""

    def __init__(self, port, on_page=None):
        self.port = port
        self.on_page = on_page
        self.buffer = bytearray()
        self.marker_count = 0

    def write(self, data):
        return self.port.write(data)

    def read_byte(self):
        return self.port.read(1)

    def read(self, size):
        while len(self.buffer) < size:
            byte = self.read_byte()
            if not byte:
                break
            if byte == RESET_BYTE:
                self.marker_count += 1
                if self.marker_count == RESET_LENGTH:
                    raise PhysicalReset("SW22 reset the board")
            elif not self.buffer and not self.marker_count and byte == PHASE_TOGGLE:
                raise PhysicalPhaseToggle("SW20 changed the trace version")
            elif (not self.buffer and not self.marker_count and
                  PAGE_BASE <= byte[0] < PAGE_BASE + len(LCD_PAGES)):
                if self.on_page is not None:
                    self.on_page(LCD_PAGES[byte[0] - PAGE_BASE])
            else:
                if self.marker_count:
                    self.buffer.extend(RESET_BYTE * self.marker_count)
                    self.marker_count = 0
                self.buffer.extend(byte)
        data = bytes(self.buffer[:size])
        del self.buffer[:size]
        return data


def address(value):
    n = int(value, 0) if isinstance(value, str) else value
    if type(n) is not int or n < 0 or n >= 1 << 64 or n & 1:
        raise ValueError(f"Expected an even Rocket address, got {value!r}")
    if n > MASK and not (n >> 38 == (1 << 26) - 1):
        raise ValueError(f"Address {n:#x} does not fit the Rocket predictor's 39 bits")
    return n & MASK


def chunks(n):
    return bytes((n >> shift) & 127 for shift in (35, 28, 21, 14, 7, 0))


def encode(event):
    pc = address(event["pc"])
    length = event.get("length")
    if length is None:
        if pc & 2:
            raise ValueError("Supply length=2 or 4 for a halfword-offset instruction")
        length = 4  # original EDGE traces use aligned 32-bit RV64I instructions
    if type(length) is not int or length not in (2, 4):
        raise ValueError("Instruction length must be 2 or 4 bytes")
    parcel = (pc + length - 2) & MASK
    fetch = address(event.get("fetch_pc", parcel & ~3))
    if (fetch >> 2) != (parcel >> 2) or fetch > parcel:
        raise ValueError("Fetch address must select the packet containing the last instruction parcel")
    kind = KINDS.index(event.get("kind", "branch"))
    actual = event["taken"]
    if type(actual) is not bool or (kind and not actual):
        raise ValueError("taken must be boolean and jumps/calls/returns must be taken")
    known = event.get("target") is not None
    target = address(event["target"]) if known else 0
    flags = actual | kind << 1 | (parcel >> 1 & 1) << 3 | known << 4
    flags |= (1 << 6) | (int(length == 2) << 5)  # length present, then 16-bit instruction flag
    return b"\xa1" + bytes([flags]) + chunks(fetch) + chunks(target), fetch


def read(port, n, stage):
    data = port.read(n)
    if len(data) != n:
        hint = (" In manual mode press SW23 to process the queued branch." if stage == "Prediction" else
                " Check that SW5 is low and the Rocket replay bitstream is loaded.")
        raise TimeoutError(f"{stage}: received {len(data)}/{n} bytes.{hint}")
    return data


def ack(port, expected, stage):
    if read(port, 1, stage) != bytes([expected]):
        raise ValueError(f"{stage}: unexpected acknowledgement. Check the Rocket LCD image.")


def replay(port, trace, on_result=None, *, phase_toggle=False):
    records = [(e, *encode(e)) for e in trace["events"]]
    port.write(b"\xa2" if phase_toggle else b"\xa0")
    ack(port, 0xD0, "Reset")
    LOG.info("[RESET ACK] Cold Rocket predictor. Uploading %d records.", len(records))
    rows = []
    for n, (event, packet, fetch) in enumerate(records, 1):
        port.write(packet)
        ack(port, 0xD1, "Upload")
        LOG.info("[UPLOAD ACK %d/%d] PC %s. Branch ready. In manual mode press SW23 to process the branch; SW21 browses its LCD pages.", n, len(records), event["pc"])
        if n == len(records):
            LOG.info("[TRACE UPLOADED] Final record acknowledged.")
        data = read(port, 9, "Prediction")
        tag, history, index_low, flags = data[:4]
        if tag != 0xD2 or flags & 0xE0 or bool(flags & 1) != event["taken"]:
            raise ValueError(f"Invalid result for record {n}")
        index = ((flags & 4) << 6) | index_low
        predicted = bool(flags & 2)
        hit = predicted == event["taken"]
        row = dict(event, sequence=n, fetch_pc=hex(fetch), history_before=history,
                   table_index=index, predicted_taken=predicted, direction_hit=hit,
                   btb_hit=bool(flags & 8), predicted_target=(
                       hex(int.from_bytes(data[4:], "big")) if flags & 16 else None))
        rows.append(row)
        if on_result is not None:
            on_result(row)
        LOG.info("[RESULT] H=%08s I=%03X P=%s A=%s %s", format(history, "08b"), index,
                 "T" if predicted else "N", "T" if event["taken"] else "N", "HIT" if hit else "MISS")
    port.write(b"\xaf")
    ack(port, 0xDF, "End")
    return dict(predictor="Chipyard RocketConfig ece7b9ad, serialized cold replay",
                workload={k: v for k, v in trace.items() if k != "events"},
                events=rows, records=len(rows), direction_misses=sum(not r["direction_hit"] for r in rows))


def main():
    import serial
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("port")
    p.add_argument("trace", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("--timeout", type=float, default=120)
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    trace = json.loads(args.trace.read_text())
    with serial.Serial(args.port, 115200, timeout=args.timeout, write_timeout=5) as port:
        time.sleep(0.05)
        port.reset_input_buffer()
        try:
            report = replay(ResetAwarePort(port), trace)
        except PhysicalReset:
            LOG.info("[SW22 RESET] Replay cancelled.")
            return
    temp = args.report.with_suffix(args.report.suffix + ".tmp")
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(args.report)
    LOG.info("[REPORT SAVED] %s", args.report)


if __name__ == "__main__":
    main()
