"""Run VHDL tests, sample UART pins and verify the same host decoder used in the lab."""
import json
import logging
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from argparse import ArgumentParser
from replay import replay

class CapturedPort:
    def __init__(self,requests,replies):
        self.requests=iter(requests)
        self.replies=iter(replies)
    def write(self,data):
        assert list(data)==[next(self.requests)], "Host request differs from UART stimulus"
    def read(self,count):
        return bytes(next(self.replies) for _ in range(count))

def verify(output):
    project=Path(__file__).resolve().parents[1]
    traces=[json.loads((project/"examples"/name).read_text()) for name in ("trace.json","candidate-trace.json")]
    requests=[]
    for trace in traces:
        requests.append(254)
        for e in trace["events"]:
            requests.append(2*((int(e["pc"],16)>>2)%64)+int(e["taken"]))
        requests.append(255)
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        def ghdl(*cmd):
            subprocess.run(["ghdl",*cmd],cwd=work,check=True)
        ghdl("-a","--std=93",*[str(project/f) for f in ("uart_link.vhd","lcd_16x2.vhd","edge_demo.vhd","tb_lcd.vhd","tb_edge_demo.vhd","tb_live.vhd")])
        ghdl("--elab-run","--std=93","tb_edge_demo","--assert-level=error")
        ghdl("--elab-run","--std=93","tb_lcd","--assert-level=error")
        (work/"requests.txt").write_text("".join(f"{b}\n" for b in requests))
        ghdl("--elab-run","--std=93","tb_live","--assert-level=error")
        port=CapturedPort(requests,map(int,(work/"reply.txt").read_text().split()))
        for name,trace,total in zip(("baseline","branchless"),traces,(10,2)):
            report=replay(port,trace,"GHDL simulation of EDGE UART pins")
            counters=[1]*64
            for event in report["events"]:
                idx=event["table_index"]
                before=counters[idx]
                counters[idx]=max(0,min(3,before+(1 if event["taken"] else -1)))
                assert before==event["state_before"] and counters[idx]==event["state_after"]
            assert report["misses"]==total
            if output:
                output.mkdir(exist_ok=True,parents=True)
                path=output/(name+"-sim-report.json")
                path.write_text(json.dumps(report,indent=2)+"\n")
                logging.info("[REPORT SAVED] %s",path)
        assert next(port.requests,None) is None and next(port.replies,None) is None

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path)
    p.add_argument("--debug",action="store_true")
    args=p.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO,format="%(message)s")
    verify(args.output)
