import json
from io import BytesIO
from types import SimpleNamespace
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from replay import (
    LCD_PAGES, PAGE_BASE, PHASE_TOGGLE, RESET_BYTE, RESET_LENGTH,
    PhysicalPhaseToggle, PhysicalReset, ResetAwarePort, encode, replay,
)


class Pins:
    def __init__(self, binary):
        self.automatic = False
        self.capture_pages = False
        self.pages = []
        self.legacy_sender = False
        self.proc = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def command(self, s):
        self.proc.stdin.write(s + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, f"Simulation terminated during {s}"
        return line.rstrip("\n")

    def write(self, data):
        if self.legacy_sender and data[0] == 0xA1:
            data = data[:1] + bytes([data[1] & 31]) + data[2:]
        self.command("write " + data.hex(" "))

    def read(self, n):
        if n == 9 and self.automatic:
            self.command("tick 275000")
        elif n == 9:
            self.step()
            result = bytes(int(b, 16) for b in self.command(f"read {n}").split())
            assert len(result) == 9, "a single SW23 press must return the UART result"
            predicted = result[3] >> 1 & 1
            actual = result[3] & 1
            leds = (predicted ^ actual) << 2 | actual << 1 | predicted
            assert self.command("pins") == f"{leds} 0", "LEDs must reflect the resolved direction"
            if self.capture_pages:
                pages = [self.screen()]
                for page_index in (4, 2):
                    self.press()
                    assert self.read(1) == bytes([PAGE_BASE + page_index])
                    pages.append(self.screen())
                self.pages.append(pages)
                assert self.command("read 1") == "", "SW21 must not send another result"
            return result
        return bytes(int(b,16) for b in self.command(f"read {n}").split())

    def step(self):
        self.command("step 1")
        self.command("step 0")

    def press(self):
        self.command("page 1")
        self.command("page 0")

    def reset(self, selected):
        self.command(f"reset {selected}")
        assert self.read(RESET_LENGTH) == RESET_BYTE * RESET_LENGTH

    def screen(self):
        self.command("tick 275000")
        return self.command("screen")


def check_report(report):
    h, table = 0, [False] * 512
    for row in report["events"]:
        pc = int(row["fetch_pc"], 16)
        slot = ((pc >> 2) & 511) ^ ((pc >> 11) & 3) ^ ((((221*h) & 255) >> 5) << 6)
        branch = row.get("kind", "branch") == "branch"
        assert (row["history_before"], row["table_index"], row["predicted_taken"]) == (
            h, slot, table[slot] if branch else True), row
        if branch:
            table[slot] = row["taken"]
            h = (h >> 1) | (int(row["taken"]) << 7)


def check_physical_reset(pins, event):
    packet, _ = encode(event)
    raw_port = SimpleNamespace(
        read=lambda size: bytes(int(byte, 16) for byte in pins.command(f"read {size}").split())
    )

    # F1 can appear inside a normal reply, including consecutive occurrences.
    frame = bytes.fromhex("D2 F1 F1 01 00 00 00 00 00")
    decoded = ResetAwarePort(BytesIO(frame))
    assert decoded.read(1) + decoded.read(8) == frame

    for during_reply in (False, True):
        pins.write(b"\xa0")
        assert pins.read(1) == b"\xd0"
        pins.write(packet)
        assert pins.read(1) == b"\xd1"
        if during_reply:
            pins.step()
            pins.command("tick 6200")
        pins.command("resetkey 1")
        decoded = ResetAwarePort(raw_port)
        try:
            decoded.read(9)
        except PhysicalReset:
            pass
        else:
            raise AssertionError("SW22 marker was lost")
        pins.command("tick 100000")
        assert raw_port.read(1) == b"", "holding SW22 notified more than once"
        pins.command("resetkey 0")
        pins.command("tick 600")

    report = replay(pins, {"events": [event]})
    check_report(report)
    assert report["records"] == 1


def check_page_uart(pins, event):
    packet, _ = encode(event)
    pages = []
    observed = []
    # A legitimate history byte can look like a page event inside a D2 reply.
    sample = bytes.fromhex("E9 D2 E9 05 01 00 00 00 00 00 ED")
    decoded = ResetAwarePort(BytesIO(sample), pages.append)
    assert decoded.read(9) == sample[1:-1]
    assert decoded.read(1) == b"" and pages == ["sources", "target"]

    raw_port = SimpleNamespace(
        write=pins.write,
        read=lambda size: bytes(int(byte, 16) for byte in pins.command(f"read {size}").split())
    )
    pages.clear()
    decoded = ResetAwarePort(raw_port, pages.append)
    pins.write(b"\xa0")
    assert decoded.read(1) == b"\xd0"
    pins.write(packet)
    assert decoded.read(1) == b"\xd1"
    pins.step()
    pins.press()  # request a page while the result UART frame is still in flight
    assert decoded.read(9)[0] == 0xD2
    assert decoded.read(1) == b"" and pages == ["result"]
    for page in ("history", "prediction"):
        pins.press()
        assert decoded.read(1) == b"" and pages[-1] == page
    # A fresh session still delivers exactly one decoded callback per branch.
    report = replay(pins, {"events": [event]}, on_result=observed.append)
    assert observed == report["events"]


def check_phase_toggle(pins, event):
    frame = bytes.fromhex("D2 EE 05 01 00 00 00 00 00")
    decoded = ResetAwarePort(BytesIO(frame + PHASE_TOGGLE))
    assert decoded.read(9) == frame
    try:
        decoded.read(1)
    except PhysicalPhaseToggle:
        pass
    else:
        raise AssertionError("SW20 marker was lost after the result")

    packet, _ = encode(event)
    for stage in ("pending", "inflight", "ended"):
        pins.write(b"\xa2")
        assert pins.read(1) == b"\xd0"
        pins.write(packet)
        assert pins.read(1) == b"\xd1"
        if stage == "inflight":
            pins.step()
            pins.command("tick 6200")
        elif stage == "ended":
            assert pins.read(9)[0] == 0xD2
            pins.write(b"\xaf")
            assert pins.read(1) == b"\xdf"
        pins.command("phase 1")
        if stage == "inflight":
            result = pins.command("read 9").split()
            assert len(result) == 9 and result[0] == "d2"
        assert pins.read(1) == PHASE_TOGGLE, stage
        pins.step()
        pins.press()
        pins.write(packet)
        assert pins.command("pins") == "0 0", "direction indicators should clear on a phase change"
        assert pins.read(1) == b"", "the old trace still responds"
        assert pins.screen().endswith("|CHANGING TRACE  ")
        report = replay(pins, {"events": [event]}, phase_toggle=True)
        check_report(report)
        assert pins.read(1) == b"", "holding SW20 notified more than once"
        pins.command("phase 0")

    pins.write(b"\xa0")
    assert pins.read(1) == b"\xd0"
    pins.command("phase 1")
    pins.command("phase 0")
    assert pins.read(1) == b"", "standard CLI sessions do not enable SW20"


def main(binary):
    pins = Pins(binary)
    try:
        pins.reset(0)
        pins.command("tick 3400000")
        assert pins.command("screen") == "ROCKET PREDICTOR|PRESS SW23      "
        assert pins.command("pins") == "0 0", "LEDs should start dark"
        pins.press()
        assert pins.screen() == "ROCKET PREDICTOR|PRESS SW23      ", "SW21 advanced an idle trace"
        pins.command("step 1")
        identity = "#01 008000000C:1|"
        first = identity + "PRED: NOT TAKEN "
        assert pins.screen() == first
        assert pins.command("pins") == "6 0", "D4 and D5 should light immediately on N/T"
        assert pins.screen() == first, "held button advanced twice"
        pins.command("step 0")
        pins.command("page 1")
        result = identity + "P:N A:T MISS    "
        assert pins.screen() == result
        assert pins.screen() == result, "held SW21 changed more than one page"
        pins.command("page 0")
        pins.press()
        assert pins.screen() == "H:00000000 I:003|BTB LOOKUP: MISS"
        assert pins.command("pins") == "6 0"
        pins.press()
        assert pins.screen() == first, "SW21 must wrap pages on the same branch"
        pins.step()
        assert pins.screen() == "#02 0080000018:1|PRED: NOT TAKEN "
        pins.step()
        assert pins.screen().startswith("#03 "), "SW23 must advance without browsing pages"
        pins.command("auto 1")
        pins.command("tick 4500000")
        pins.command("auto 0")
        last = "#10 0080000018:1|PRED: TAKEN     "
        assert pins.screen() == last
        assert pins.command("pins") == "5 0", "D3 and D5 should light on T/N"
        pins.press()
        assert pins.screen().endswith("|P:T A:N MISS    ")
        pins.press()
        assert pins.screen().startswith("H:")
        pins.press()
        assert pins.screen() == "#10 0080000018:1|PRED: TAKEN     "
        pins.step()
        assert pins.screen() == "#10 0080000018:1|PRED: TAKEN     ", "SW23 advanced beyond the final branch"
        pins.reset(1)
        pins.step()
        assert pins.screen() == "#01 0080000014:1|PRED: NOT TAKEN "
        # Auto completes five candidate events. Inspect the sixth in manual
        # mode to verify the attribution survives the switch and names event 1.
        pins.command("auto 1")
        pins.command("tick 1000100")
        pins.command("auto 0")
        assert pins.screen().startswith("#05 ")
        pins.step()
        assert "PRED:" in pins.screen()
        for f in ("trace.json", "candidate-trace.json"):
            trace = json.loads((ROOT/"examples"/f).read_text())
            report = replay(pins, trace)
            check_report(report)
            print(f'{f}: {report["records"]} steps, {report["direction_misses"]} direction misses')
        events = [
            dict(pc="0x4000001900", kind="call", taken=True, target="0x4100001102"),
            dict(pc="0x4100001102", length=2, kind="return", taken=True, target="0x4000001904"),
            dict(pc="0x4000001900", kind="call", taken=True, target="0x4100001102"),
            dict(pc="0x4100001102", length=2, kind="return", taken=True, target="0x4000001904"),
            dict(pc="0x80001ffe", length=4, fetch_pc="0x80002000", taken=True),
            dict(pc="0x80001ffe", length=4, fetch_pc="0x80002000", taken=False),
        ]
        pins.capture_pages = True
        report = replay(pins, {"events":events})
        check_report(report)
        rows = report["events"]
        assert rows[1]["predicted_target"] == "0x4000001904", rows[1]
        assert rows[2]["btb_hit"] and rows[2]["predicted_target"] == "0x4100001102", rows[2]
        assert rows[3]["predicted_target"] == "0x4000001904", rows[3]
        assert pins.pages[1][3] == pins.pages[0][3]
        assert pins.pages[5][2] == "H:10000000 I:100|BTB LOOKUP: MISS"
        assert pins.pages[5][1].endswith("|P:N A:N HIT     ")
        demo = json.loads((ROOT/"examples"/"prediction-sources.json").read_text())
        jumps = replay(pins, demo)["events"]
        assert all(j["direction_hit"] for j in jumps)
        assert pins.pages[-2][1].endswith("|P:T A:T HIT     ")

        alias_trace = json.loads((ROOT/"examples"/"bht-last-trainer.json").read_text())
        pins.pages.clear()
        report = replay(pins, alias_trace)
        check_report(report)

        # Two adjacent compressed instructions share a fetch packet. The
        # second can also be fetched starting at a different halfword.
        small = [dict(pc=hex(pc), length=2, fetch_pc=hex(fetch), taken=False)
                 for pc, fetch in [(0x1000,0x1000),(0x1002,0x1000),(0x1002,0x1002)]]
        split = dict(pc="0x1ffe", length=4, fetch_pc="0x2000", taken=False)
        pins.pages.clear()
        replay(pins, {"events":small + [split,split]})

        pins.legacy_sender = True
        replay(pins, {"events":[split, split]})
        pins.legacy_sender = False

        assert replay(pins, {"events":[]})["records"] == 0
        assert pins.screen() == "ROCKET PREDICTOR|TRACE EMPTY     "
        pins.command("auto 1")
        pins.automatic = True
        auto_trace = json.loads((ROOT/"examples"/"candidate-trace.json").read_text())
        auto_report = replay(pins, auto_trace)
        check_report(auto_report)
        assert auto_report["direction_misses"] == 5
        assert pins.screen().endswith("|PRED: NOT TAKEN ")
        try:
            encode(dict(pc="0x1002",taken=True))
        except ValueError:
            pass
        else:
            raise AssertionError("missing instruction length accepted")
        pins.command("auto 0")
        for _ in range(2):
            pins.command("mode 1")
            pins.command("tick 1200000")
            assert pins.command("pins") == "0 0", "fuzz mode reports over LCD and UART"
            assert pins.read(32) == b"P=AAD49B4D M=1B/02 C=018E/0150\r\n"
            assert pins.screen() == "MISSES 27 -> 02 |CYC 018E > 0150h"
            pins.command("mode 0")
            pins.command("tick 600000")
            assert pins.screen() == "ROCKET PREDICTOR|PRESS SW23      "
            pins.automatic = False
            report = replay(pins, {"events": auto_trace["events"][:1]})
            check_report(report)
        check_physical_reset(pins, auto_trace["events"][0])
        check_page_uart(pins, auto_trace["events"][0])
        check_phase_toggle(pins, auto_trace["events"][0])
        print("PASS only D3/D4/D5 show branch direction; D5 lights immediately on a miss")
        print("PASS SW20 switches a queued, in-flight, or completed trace and preserves UART framing")
        print("PASS SW21 page events arrive between replies and preserve the branch result")
        print("PASS SW22 cancels pending and in-flight replay, notifies once, and permits a fresh UART session")
        print("PASS two SW5 round trips, UART, LCD and cold replay")
        print("PASS independent SW23 progression and SW21 page browsing, held buttons, all three LCD pages, BHT/BTB/RAS attribution, target verdicts, and manual/automatic UART")
    finally:
        pins.proc.stdin.close()
        pins.proc.wait(timeout=10)


if __name__ == "__main__":
    main(sys.argv[1])
