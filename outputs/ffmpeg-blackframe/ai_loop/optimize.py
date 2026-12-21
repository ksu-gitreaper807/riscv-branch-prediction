"""Feedback-guided search over edits to the FFmpeg blackframe RV64I row kernel."""
import argparse
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
BOARD = DEMO.parent / "edge-rocket-lcd"
sys.path[:0] = [str(DEMO), str(BOARD), str(BOARD / "tests")]
from rewrite import CONTRACT, clean_body
from learner import choose
from capture import capture
from check import Pins
from replay import replay

# These edits affect the measured loop only. The output check and input stay independent.
CHOICES = {f"{n}x-{style}": (n, style) for n in (1, 4, 8) for style in ("backedge", "exit")}


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n")


def source_for(choice):
    n, style = CHOICES[choice]
    base = (DEMO / "row.S").read_text()
    head, tail = base.split("region_begin:\n", 1)
    tail = tail.split("\nregion_end:", 1)[1]
    # Peel the compile-time remainder once, including for short rows.
    pixel = "    lbu t3, 0(t0)\n    sltiu t3, t3, 32\n    add t2, t2, t3\n"
    body = "region_begin:\n"
    if n > 1:
        body += f"    .rept WIDTH % {n}\n{pixel}    addi t0, t0, 1\n    .endr\n"
    body += f"    .if WIDTH >= {n}\n.Lgroup:\n"
    for offset in range(n):
        body += pixel.replace("0(t0)", f"{offset}(t0)")
    body += f"    addi t0, t0, {n}\n"
    if style == "backedge":
        body += "    bne t0, t1, .Lgroup\n"
    else:
        body += "    beq t0, t1, region_end\n    j .Lgroup\n"
    return head + body + "    .endif\nregion_end:" + tail


def ffmpeg_percentage(data):
    proc = subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
        "-pix_fmt", "gray", "-s", f"{len(data)}x1", "-i", "pipe:0",
        "-vf", "blackframe=amount=0:threshold=32,metadata=print:key=lavfi.blackframe.pblack:file=-",
        "-f", "null", "-"], input=data, capture_output=True, check=True)
    match = re.search(rb"lavfi.blackframe.pblack=(\d+)", proc.stdout)
    expected = 100 * sum(v < 32 for v in data) // len(data)
    if not match or int(match[1]) != expected:
        raise ValueError("FFmpeg disagrees with the independent dark-pixel oracle")
    return expected


def run_kernel(root, source, data):
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        row = work / "row.bin"
        row.write_bytes(data)
        src = work / "row.S"
        src.write_text(source)
        (work / "fixture.h").write_text(
            f'#define WIDTH {len(data)}\n#define EXPECTED {sum(v < 32 for v in data)}\n'
            f'#define ROW_PATH {json.dumps(str(row))}\n')
        return capture(root, src, work, include_jumps=True)


@contextmanager
def backend(args):
    if args.port:
        import serial
        with serial.Serial(args.port, 115200, timeout=120, write_timeout=5) as port:
            time.sleep(.05)
            port.reset_input_buffer()
            yield port
    else:
        pins = Pins(args.sim)
        try:
            yield pins
        finally:
            pins.proc.stdin.close()
            pins.proc.wait(timeout=15)


def post_json(url, payload, directory, headers):
    save(directory / "request.json", payload)
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type":"application/json", **headers})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def validate_decision(decision, remaining):
    if remaining is None:
        if not isinstance(decision, dict) or not isinstance(decision.get("reason"), str) or not decision["reason"].strip():
            raise ValueError("Include an assembly body and a reason")
        clean_body(decision.get("assembly"))
        return
    if (not isinstance(decision, dict) or decision.get("edit") not in remaining
            or not isinstance(decision.get("reason"), str) or not decision["reason"].strip()):
        raise ValueError(f"Choose one of {remaining} and include a reason.")


def propose(args, results, best, remaining, directory):
    report = json.loads((args.out / best / "report.json").read_text())
    misses = [e for e in report["events"] if not e["direction_hit"]]
    if args.proposer == "learner":
        baseline = json.loads((args.out / "1x-backedge" / "report.json").read_text())
        decision = choose(results, baseline, remaining)
        save(directory / "decision.json", dict(model="Bayesian linear surrogate", **decision))
        return decision["edit"]
    prompt = json.dumps(dict(
        task="Select one available source edit to minimize conditional direction misses. Tie-break on Rocket loop cycles. Explain your hypothesis in one sentence.",
        semantics="Count unsigned luma bytes strictly below 32. Nx unrolls by N. backedge branches when more pixels remain. exit branches when finished and adds a direct jump to repeat.",
        incumbent=best, incumbent_source=(args.out / best / "row.S").read_text().split("region_begin:\n")[1].split("region_end:")[0],
        scores=results, branches_by_pc=dict(Counter(e["pc"] for e in report["events"] if e["kind"]=="branch")),
        misses_by_pc=dict(Counter(e["pc"] for e in misses)), sample_misses=misses[:6], available=remaining))
    schema = dict(type="object", properties=dict(edit=dict(type="string", enum=remaining),
                  reason=dict(type="string")), required=["edit","reason"])
    if args.proposer in ("chatgpt", "openai", "reviewer"):
        remaining = None
        context = json.loads(prompt)
        context.pop("available")
        fields = ["sequence", "pc", "history_before", "table_index", "predicted_taken", "taken"]
        events = report["events"]
        sample = events if len(events) <= 1024 else events[:512] + events[-512:]
        context["trace"] = dict(fields=fields, total_events=len(events),
                                rows=[[event[k] for k in fields] for event in sample])
        if results:
            last = next(reversed(results))
            last_src = args.out / last / "row.S"
            if last != best and last_src.exists():
                context["previous_source"] = last_src.read_text().split("region_begin:\n")[1].split("region_end:")[0]
        context.update(task="Write your own RV64I loop body to minimize direction misses, then cycles. Return JSON with assembly and reason.",
                       semantics=CONTRACT, previous_attempts=results)
        prompt = json.dumps(context)
        schema = dict(type="object", properties=dict(assembly=dict(type="string"), reason=dict(type="string")),
                      required=["assembly","reason"])
    if args.proposer in ("chatgpt", "reviewer"):
        review = args.proposer == "reviewer"
        prompt_file = directory / ("review-packet.txt" if review else "chatgpt-prompt.txt")
        reply_keys = '"assembly", "reason", and "author"' if review else '"assembly" and "reason"'
        prompt_file.write_text(
            f"Return one JSON object with keys {reply_keys}.\n" +
            json.dumps(json.loads(prompt), indent=2) + "\n")
        print(f"Review {prompt_file.resolve()} and submit a JSON reply.", flush=True)
        while True:
            try:
                raw = input("Reply (JSON or @path to reply file)> ").strip()
                decision = json.loads(Path(raw[1:]).read_text() if raw.startswith("@") else raw)
                validate_decision(decision, remaining)
                if review and not (isinstance(decision.get("author"), str) and decision["author"].strip()):
                    raise ValueError("Identify the reviewer or external agent in author")
                break
            except (OSError, ValueError) as error:
                print(error, flush=True)
        model = decision["author"] if review else "ChatGPT (interactive reply)"
    elif args.proposer == "openai":
        schema["additionalProperties"] = False
        req = dict(model=args.openai_model, input=prompt, store=False,
                   text={"format":dict(type="json_schema", name="edit_proposal",
                                       strict=True, schema=schema)})
        reply = post_json("https://api.openai.com/v1/responses", req, directory,
                          {"Authorization":"Bearer " + os.environ["OPENAI_API_KEY"]})
        if reply.get("status") != "completed":
            raise RuntimeError(f"OpenAI response status: {reply.get('status')}")
        parts = [part["text"] for item in reply["output"] if item["type"] == "message"
                 for part in item["content"] if part["type"] == "output_text"]
        if not parts:
            raise ValueError("OpenAI returned no edit proposal")
        decision = json.loads("".join(parts))
        model = reply["model"]
    else:
        req = dict(model=args.model, prompt=prompt, stream=False, format=schema,
                   options=dict(temperature=0, num_predict=220))
        reply = post_json(args.ollama.rstrip("/") + "/api/generate", req, directory, {})
        decision = json.loads(reply["response"])
        model = reply["model"]
    validate_decision(decision, remaining)
    if remaining is None:
        attribution = "author" if args.proposer == "reviewer" else "model"
        save(directory / "decision.json", {attribution: model, "assembly": decision["assembly"],
                                           "reason": decision["reason"]})
        return clean_body(decision["assembly"])
    save(directory / "decision.json", dict(model=model, edit=decision["edit"], reason=decision["reason"]))
    return decision["edit"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chipyard",type=Path,default=Path.home()/"Desktop/chipyard")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--row",type=Path,default=DEMO/"luma-row.bin")
    p.add_argument("--ollama",default=os.getenv("OLLAMA_URL","http://localhost:11434"))
    p.add_argument("--model",help="Use this Ollama LLM instead of the built-in active learner")
    p.add_argument("--proposer",choices=["chatgpt","openai","learner","ollama","reviewer"],
                   help="Default: interactive ChatGPT. Select openai for unattended API requests.")
    p.add_argument("--openai-model",default=os.getenv("OPENAI_MODEL","gpt-4.1"))
    p.add_argument("--rounds",type=int,default=3)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--sim",type=Path)
    g.add_argument("--port")
    a=p.parse_args()
    a.proposer = a.proposer or ("ollama" if a.model else "chatgpt")
    if a.proposer == "openai" and not os.getenv("OPENAI_API_KEY"):
        p.error("--proposer openai requires OPENAI_API_KEY")
    if a.proposer == "ollama" and not a.model:
        p.error("--proposer ollama requires --model")
    if a.model and a.proposer != "ollama":
        p.error("--model selects an Ollama model. For OpenAI use --openai-model.")
    if a.rounds < 1 or (a.proposer in ("ollama","learner") and a.rounds >= len(CHOICES)):
        p.error("Use a positive round count (at most five for predefined edits)")
    root=a.chipyard.resolve()
    row=a.row.read_bytes()
    if not row: p.error("The benchmark needs at least one pixel")
    a.out.mkdir(parents=True, exist_ok=False)
    fixtures=[row,bytes([0]),bytes([255])*9,bytes([0,31,32,33,255]*5)]
    percentages=[ffmpeg_percentage(data) for data in fixtures]
    scores={}
    best=None
    choice="1x-backedge"
    with backend(a) as port:
        for round_no in range(a.rounds+1):
            body = None
            if round_no:
                step=a.out/f"proposal-{round_no}"
                step.mkdir()
                try:
                    choice=propose(a,scores,best,sorted(set(CHOICES)-scores.keys()),step)
                except ValueError as error:
                    if a.proposer != "openai":
                        raise
                    key=f"rewrite-{round_no}"
                    scores[key]=dict(rejected=str(error))
                    save(step/"rejected.json",scores[key])
                    summary=json.loads((a.out/"summary.json").read_text())
                    summary["versions"]=scores
                    save(a.out/"summary.json",summary)
                    continue
                if a.proposer in ("chatgpt","openai","reviewer"):
                    body = choice
                    choice = f"rewrite-{round_no}"
            directory=a.out/choice
            directory.mkdir()
            if body is None:
                source=source_for(choice)
            else:
                base = (DEMO/"row.S").read_text()
                prefix, rest = base.split("region_begin:\n", 1)
                source = prefix + "region_begin:\n" + body + "region_end:" + rest.split("\nregion_end:",1)[1]
            (directory/"row.S").write_text(source)
            if body is not None and a.proposer == "reviewer":
                incumbent = (a.out / best / "row.S").read_text()
                patch = difflib.unified_diff(incumbent.splitlines(True), source.splitlines(True),
                                             fromfile=f"{best}/row.S", tofile=f"{choice}/row.S")
                (directory / "review.diff").write_text("".join(patch))
            try:
                trace=run_kernel(root,source,row)
                for fixture in fixtures[1:]:
                    run_kernel(root,source,fixture)
            except (RuntimeError, ValueError, StopIteration, subprocess.SubprocessError) as error:
                scores[choice]=dict(rejected=str(error) or type(error).__name__)
                save(directory/"rejected.json",scores[choice])
                if not best: raise
            else:
                save(directory/"trace.json",trace)
                report=replay(port,trace)
                save(directory/"report.json",report)
                scores[choice]=dict(misses=report["direction_misses"], cycles=trace["loop_cycles"],
                    conditionals=sum(e["kind"]=="branch" for e in trace["events"]),
                    jumps=sum(e["kind"]=="jump" for e in trace["events"]))
                best=min((c for c in scores if "misses" in scores[c]),
                         key=lambda c:(scores[c]["misses"],scores[c]["cycles"]))
            save(a.out/"summary.json",dict(best=best, versions=scores,
                proposer={"chatgpt":"ChatGPT (interactive reply)", "openai":a.openai_model,
                          "ollama":a.model, "learner":"Bayesian linear surrogate", "reviewer":"Reviewer-submitted JSON"}[a.proposer],
                backend="physical FPGA" if a.port else "Verilated EDGE board RTL",
                row_sha256=hashlib.sha256(row).hexdigest(),
                checked_dark_counts=[sum(v<32 for v in data) for data in fixtures],
                ffmpeg_dark_percentages=percentages, checked_widths=list(map(len,fixtures))))
            print(choice, scores[choice], "best:", best, flush=True)


if __name__=="__main__":
    main()
