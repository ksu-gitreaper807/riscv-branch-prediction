"""Make a candidate source copy from measured misses and a model's edit."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

SCHEMA={"type":"object","properties":{k:{"type":"string"} for k in ("original","replacement","reason")},
        "required":["original","replacement","reason"],"additionalProperties":False}

def request_edit(prompt):
    executable = shutil.which("codex")
    if not executable:
        raise RuntimeError("Install/sign in to Codex CLI, or use --prompt and --response with your AI editor.")
    with tempfile.TemporaryDirectory() as tmp:
        scope=Path(tmp)
        schema=scope/"schema.json"
        answer=scope/"answer.json"
        schema.write_text(json.dumps(SCHEMA))
        subprocess.run([executable,"exec","--skip-git-repo-check","--ephemeral","--sandbox","read-only",
                        "--output-schema",str(schema),"-o",str(answer),"-"],
                       cwd=scope,input=prompt,text=True,check=True)
        return json.loads(answer.read_text())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("candidate",type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--prompt",type=Path,help="export a prompt for a chat editor")
    mode.add_argument("--response",type=Path,help="apply a saved AI JSON edit")
    a=p.parse_args()
    report=json.loads(a.report.read_text())
    raw=a.source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=report["workload"]["source_sha256"]:
        raise ValueError("Source differs from the measured build")
    src=raw.decode("utf-8")
    prompt=("Use the attached measured branch report to propose one behavior-preserving source edit. "
            "Preserve measurement labels, inputs, output checks, and termination. Use one exact unique "
            "source substring. Return only a JSON object with string fields original, replacement, reason.\n"
            +json.dumps(report)+"\nSOURCE\n"+src)
    if a.prompt:
        with a.prompt.open("x",encoding="utf-8") as f: f.write(prompt)
        print("[AI PROMPT SAVED]",a.prompt)
        return
    if a.candidate.exists():
        raise FileExistsError(a.candidate)
    print("[AI EDIT] Reading response" if a.response else "[AI EDIT] Requesting a candidate from Codex",flush=True)
    answer=json.loads(a.response.read_text()) if a.response else request_edit(prompt)
    old,new=answer["original"],answer["replacement"]
    if not old or old==new or src.count(old)!=1:
        raise ValueError("The proposed edit must change one unique source substring")
    with a.candidate.open("xb") as f: f.write(src.replace(old,new,1).encode("utf-8"))
    print("[CANDIDATE SAVED]",a.candidate,answer["reason"])

if __name__=="__main__": main()
