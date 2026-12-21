import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from replay import encode, replay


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
            assert self.command("pins").endswith(" 1"), "pending LED"
            pages = []
            for page in range(6):
                self.press()
                if self.capture_pages:
                    pages.append(self.screen())
                    if page < 4:
                        assert self.command("read 1") == "", "UART result before reveal"
            if self.capture_pages:
                self.pages.append(pages)
        return bytes(int(b,16) for b in self.command(f"read {n}").split())

    def press(self):
        self.command("step 1")
        self.command("step 0")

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


def main(binary):
    pins = Pins(binary)
    try:
        pins.command("reset 0")
        pins.command("tick 3400000")
        assert pins.command("screen") == "ROCKET PREDICTOR|PRESS SW21      "
        pins.command("step 1")
        identity = "#01 008000000C:1|"
        first = identity + "PRED: NOT TAKEN "
        assert pins.screen() == first
        assert pins.screen() == first, "held button advanced twice"
        pins.command("step 0")
        pins.press()
        assert pins.screen() == "DIR: BHT        |TARGET: NONE    "
        pins.press()
        assert pins.screen() == "H:00000000 I:003|BTB LOOKUP: MISS"
        pins.press()
        assert pins.screen() == "NO PRIOR TRAINER|I:003 UNTRAINED "
        assert int(pins.command("pins").split()[0]) & 15 == 0, "early result on LEDs"
        pins.press()
        assert pins.screen() == identity + "P:N A:T MISS    "
        pins.press()
        assert pins.screen() == identity + "NO TARGET GUESS "
        pins.press()
        assert pins.screen() == "#02 0080000018:1|PRED: NOT TAKEN "
        pins.command("auto 1")  # resume halfway through the pending event
        pins.command("tick 4500000")
        pins.command("auto 0")
        assert int(pins.command("pins").split()[0]) & 32, "automatic completion"
        last = "#10 0080000018:1|P:T A:N MISS    "
        assert pins.screen() == last
        pins.press()
        assert pins.screen().endswith("|FALL-THROUGH    ")
        pins.press()
        assert pins.screen() == last
        pins.command("reset 1")
        pins.press()
        assert pins.screen() == "#01 0080000014:1|PRED: NOT TAKEN "
        # Auto completes five candidate events. Inspect the sixth in manual
        # mode to verify the attribution survives the switch and names event 1.
        pins.command("auto 1")
        pins.command("tick 1000100")
        pins.command("auto 0")
        assert pins.screen().startswith("#05 ")
        for _ in range(5):  # target check, next prediction, methods, context, trainer
            pins.press()
        assert pins.screen() == "LAST: 0080000014|I:005 SAME      "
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
        assert pins.pages[0][1] == "DIR: CALL TAKEN |TARGET: NONE    "
        assert pins.pages[1][1] == "DIR: RET TAKEN  |TARGET: RAS     "
        assert pins.pages[2][1] == "DIR: CALL TAKEN |TARGET: BTB     "
        assert pins.pages[0][3] == "BHT TRAINER: N/A|UNCONDITIONAL   "
        assert pins.pages[1][3] == pins.pages[0][3]
        assert pins.pages[1][5].endswith("|TARGET CORRECT  ")
        assert pins.pages[5][2] == "H:10000000 I:100|BTB LOOKUP: MISS"
        assert pins.pages[5][4].endswith("|P:N A:N HIT     ")
        assert pins.pages[5][5].endswith("|FALL-THROUGH    ")
        demo = json.loads((ROOT/"examples"/"prediction-sources.json").read_text())
        jumps = replay(pins, demo)["events"]
        assert all(j["direction_hit"] for j in jumps)
        assert pins.pages[-6][1] == "DIR: BHT        |TARGET: NONE    "
        assert pins.pages[-4][1] == "DIR: RET TAKEN  |TARGET: RAS     "
        assert pins.pages[-2][1] == "DIR: JUMP TAKEN |TARGET: BTB     "
        assert pins.pages[-2][4].endswith("|P:T A:T HIT     ")
        assert pins.pages[-2][5].endswith("|TARGET WRONG    ")
        assert pins.pages[-1][5].endswith("|TARGET UNCHECKED")

        alias_trace = json.loads((ROOT/"examples"/"bht-last-trainer.json").read_text())
        pins.pages.clear()
        report = replay(pins, alias_trace)
        check_report(report)
        assert [p[3] for p in pins.pages] == [
            "NO PRIOR TRAINER|I:003 UNTRAINED ",
            "LAST: 008000000C|I:003 SAME      ",
            "BHT TRAINER: N/A|UNCONDITIONAL   ",
            "LAST: 008000000C|I:003 DIFFERENT ",
            "LAST: 008000200C|I:003 SAME      ",
            "LAST: 008000200C|I:003 DIFFERENT ",
        ]

        # Two adjacent compressed instructions share a fetch packet. The
        # second can also be fetched starting at a different halfword.
        small = [dict(pc=hex(pc), length=2, fetch_pc=hex(fetch), taken=False)
                 for pc, fetch in [(0x1000,0x1000),(0x1002,0x1000),(0x1002,0x1002)]]
        split = dict(pc="0x1ffe", length=4, fetch_pc="0x2000", taken=False)
        pins.pages.clear()
        replay(pins, {"events":small + [split,split]})
        assert pins.pages[1][3] == "LAST: 0000001000|I:002 DIFFERENT "
        assert pins.pages[2][3] == "LAST: 0000001002|I:002 SAME      "
        assert pins.pages[4][3] == "LAST: 0000001FFE|I:000 SAME      "

        pins.legacy_sender = True
        replay(pins, {"events":[split, split]})
        assert pins.pages[-2][3] == "NO PRIOR TRAINER|I:000 UNTRAINED "
        assert pins.pages[-1][3] == "END:  0000002000|I:000 SAME END  "
        pins.legacy_sender = False

        assert replay(pins, {"events":[]})["records"] == 0
        assert pins.screen() == "ROCKET PREDICTOR|TRACE EMPTY     "
        pins.command("auto 1")
        pins.automatic = True
        auto_trace = json.loads((ROOT/"examples"/"candidate-trace.json").read_text())
        auto_report = replay(pins, auto_trace)
        check_report(auto_report)
        assert auto_report["direction_misses"] == 5
        assert pins.screen().endswith("|P:N A:N HIT     ")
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
            assert pins.command("pins") == "33 1"
            assert pins.read(32) == b"P=AAD49B4D M=1B/02 C=018E/0150\r\n"
            assert pins.screen() == "MISSES 27 -> 02 |CYC 018E > 0150h"
            pins.command("mode 0")
            pins.command("tick 600000")
            assert pins.screen() == "ROCKET PREDICTOR|PRESS SW21      "
            pins.automatic = False
            report = replay(pins, {"events": auto_trace["events"][:1]})
            check_report(report)
        print("PASS two SW5 round trips, UART, LCD and cold replay")
        print("PASS all six LCD pages, last BHT trainer (cold/same/different), split PC and legacy end address, prediction before resolve, BHT/BTB/RAS attribution, target verdicts, manual/automatic UART and branch counts")
    finally:
        pins.proc.stdin.close()
        pins.proc.wait(timeout=10)


if __name__ == "__main__":
    main(sys.argv[1])
