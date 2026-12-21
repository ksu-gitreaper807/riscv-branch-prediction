"""Review the measured results or stream a live demonstration to the EDGE board."""
import argparse
import json
import logging
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"tools"))
from replay import replay

SHOW=["grouped-branching","alternate-branching","alternate-masked","alternate-fixed","fault-fixed"]

def main():
    rows=json.loads((ROOT/"results"/"measurements.json").read_text())
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",help="live serial device, for example /dev/ttyUSB1 or COM5")
    parser.add_argument("--case",choices=sorted(rows),action="append",help="run one or more selected trials")
    parser.add_argument("--all",action="store_true")
    parser.add_argument("--debug",action="store_true",help="print each uploaded event and result")
    parser.add_argument("--output",type=Path,default=Path("board-reports"))
    args=parser.parse_args()
    cases=args.case or (sorted(rows) if args.all else SHOW)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING,format="%(message)s")
    port=None
    if args.port:
        import serial
        port=serial.Serial(args.port,115200,timeout=180,write_timeout=5)
        time.sleep(0.1)
        port.reset_input_buffer()
        args.output.mkdir(exist_ok=True,parents=True)
    try:
        print("Miss counts from "+("live FPGA readback" if port else "saved FPGA RTL simulation"))
        print("Cycle counts from Rocket. Periodic predictor scores from software.")
        print(f"{'Trial':24} {'Value':>6} {'Branches':>9} {'Misses':>7} {'Cold':>7} {'Warm':>7} {'Periodic':>9}")
        for case in cases:
            row=rows[case]
            misses=row["rtl_misses"]
            if port:
                print(f"Streaming {case} ...",flush=True)
                t=json.loads((ROOT/"traces"/(case+".json")).read_text())
                report=replay(port,t)
                path=args.output/(case+".json")
                tmp=path.with_suffix(".tmp")
                tmp.write_text(json.dumps(report,indent=2)+"\n")
                tmp.replace(path)
                if report["misses"]!=misses or report["branches"]!=row["branches"]:
                    raise RuntimeError(f"Board differs from RTL; inspect {path}")
                misses=report["misses"]
            print(f"{case:24} {row['checked_result']:6} {row['branches']:9} {misses:7} "
                  f"{row['rocket_cycles']:7} {row['warm_cycles']:7} {str(row.get('frozen_software_model_misses','-')):>9}",flush=True)
    finally:
        if port: port.close()

if __name__=="__main__":
    main()
