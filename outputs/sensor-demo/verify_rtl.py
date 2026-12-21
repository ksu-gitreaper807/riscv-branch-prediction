"""Capture the FPGA RTL's UART responses for every included Rocket trace."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"tools"))
from replay import replay
from periodic_predictor import profile, score

class PinCapture:
    def __init__(self, requests, replies):
        self.requests = iter(requests)
        self.replies = iter(replies)

    def write(self, data):
        if list(data) != [next(self.requests)]:
            raise ValueError("Host and testbench requests disagree")

    def read(self, count):
        return bytes(next(self.replies) for _ in range(count))

def main():
    traces = {p.stem: json.loads(p.read_text()) for p in sorted((ROOT/"traces").glob("*.json"))}
    if len(traces)!=13 or not all(t["program_passed"] for t in traces.values()):
        raise ValueError("Run build_traces.py to generate all 13 passing captures first")
    profile_table = profile(traces["training-branching"]["events"])
    requests=[]
    for t in traces.values():
        requests.append(254)
        for event in t["events"]:
            requests.append(((int(event["pc"],16)>>2)%64)*2+int(event["taken"]))
        requests.append(255)
    with TemporaryDirectory() as folder:
        work=Path(folder)
        sources = [str(ROOT/"rtl"/f) for f in ("uart_link.vhd","edge_demo.vhd","tb_live.vhd")]
        subprocess.run(["ghdl","-a","--std=93",*sources],cwd=work,check=True)
        (work/"requests.txt").write_text("".join(f"{b}\n" for b in requests))
        subprocess.run(["ghdl","--elab-run","--std=93","tb_live","--assert-level=error"],cwd=work,check=True,timeout=600)
        port=PinCapture(requests,map(int,(work/"reply.txt").read_text().split()))
        summary={}
        for name,t in traces.items():
            report=replay(port,t,"GHDL UART pin simulation")
            states=[1]*64
            for event in report["events"]:
                idx=event["table_index"]
                before=states[idx]
                states[idx]=max(0,min(3,before+(1 if event["taken"] else -1)))
                if (before,states[idx])!=(event["state_before"],event["state_after"]):
                    raise AssertionError("counter mismatch")
            row=dict(packet=t["packet"],kernel=t["kernel"],checked_result=t["checked_result"],
                     rocket_cycles=t["loop_cycles"],warm_cycles=t["warm_cycles"],branches=report["branches"],rtl_misses=report["misses"])
            if t["kernel"]=="branching":
                scored=score(profile_table,t["events"])
                row["frozen_software_model_misses"]=sum(e["miss"] for e in scored)
            summary[name]=row
        if next(port.requests,None) is not None or next(port.replies,None) is not None:
            raise AssertionError("Unconsumed UART bytes")
    (ROOT/"results"/"measurements.json").write_text(json.dumps(summary,indent=2)+"\n")

if __name__=="__main__":
    main()
