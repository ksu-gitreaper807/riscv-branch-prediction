"""Stream trace records and save a report from board replies."""
import argparse
import json
import logging
from pathlib import Path

from branch_graph import enrich

log = logging.getLogger("replay")

def receive(port, stage):
    raw = port.read(1)
    if len(raw) != 1:
        raise TimeoutError(f"{stage}: timed out. Check port and SW4. In manual mode press SW21 when D10 lights. Restart the command to reset and replay.")
    return raw[0]

def replay(port, trace, origin="EDGE Artix-7 USB UART"):
    events = trace["events"]
    for e in events:
        if type(e["taken"]) is not bool or not 0 <= int(e["pc"], 16) < 2**64:
            raise ValueError("Trace records require a hex PC and boolean taken field")
    port.write(b"\xfe")
    if receive(port,"reset") != 254:
        raise ValueError("Reset acknowledgement mismatch")
    log.info("[RESET ACK] FPGA ready; predictor initialized weakly not taken")
    log.info("[UPLOAD START] %d branch records, one outstanding at a time", len(events))
    history = []
    groups = {}
    for n, event in enumerate(events):
        pc, actual = event["pc"], event["taken"]
        idx = (int(pc,16) >> 2) & 63
        token = 2*idx + int(actual)
        port.write(bytes([token]))
        if receive(port,"upload acknowledgement") != token:
            raise ValueError(f"Record {n+1}: upload echo mismatch")
        log.debug("[UPLOAD ACK] %d/%d pc=%s index=%d", n+1,len(events),pc,idx)
        if n+1 == len(events):
            log.info("[TRACE UPLOADED] All %d records acknowledged by FPGA",len(events))
        log.debug("[WAIT FOR RESULT] SW4 low: press SW21 once when D10 lights. SW4 high: automatic.")
        b = receive(port,"prediction readback")
        if b >> 4 != (8 | (n % 8)):
            raise ValueError(f"Record {n+1}: result tag mismatch")
        before, after = (b >> 2) & 3, b & 3
        predicted = before >= 2
        if after != max(0,min(3,before+(1 if actual else -1))):
            raise ValueError(f"Record {n+1}: inconsistent predictor transition")
        hit = predicted == actual
        history.append(dict(**event,sequence=n,table_index=idx,state_before=before,
                            predicted_taken=predicted,hit=hit,state_after=after))
        group=groups.setdefault(pc,dict(pc=pc,source=event.get("source"),executions=0,misses=0))
        group["executions"] += 1
        group["misses"] += int(not hit)
        log.debug("[RESULT] #%d pc=%s predicted=%d actual=%d %s state=%d->%d",
                  n+1,pc,predicted,actual,"HIT" if hit else "MISS",before,after)
    port.write(b"\xff")
    if receive(port,"end of stream") != 255:
        raise ValueError("End acknowledgement mismatch")
    misses = sum(g["misses"] for g in groups.values())
    log.info("[READBACK COMPLETE] %d results, %d misses; end acknowledged",len(history),misses)
    return enrich(dict(origin=origin,workload={k:v for k,v in trace.items() if k!="events"},
                predictor=dict(kind="bimodal",entries=64,counter_bits=2,initial_state=1),
                branches=len(history),misses=misses,
                hot_branches=sorted(groups.values(),key=lambda g:-g["misses"]),events=history))

if __name__ == "__main__":
    import serial
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("port",help="e.g. COM5 or /dev/ttyUSB1")
    p.add_argument("trace",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("--debug",action="store_true")
    p.add_argument("--timeout",type=float,default=120,help="seconds to wait per byte or manual press")
    a=p.parse_args()
    logging.basicConfig(level=logging.DEBUG if a.debug else logging.INFO,format="%(asctime)s %(message)s",datefmt="%H:%M:%S")
    trace=json.loads(a.trace.read_text())
    with serial.Serial(a.port,115200,timeout=a.timeout,write_timeout=5) as port:
        log.info("[CONNECTED] %s 115200 baud 8N1",a.port)
        # Allow a previous in-flight reply to finish before starting a new session.
        import time
        time.sleep(.05)
        port.reset_input_buffer()
        result=replay(port,trace)
    tmp=a.report.with_suffix(a.report.suffix+".tmp")
    tmp.write_text(json.dumps(result,indent=2)+"\n")
    tmp.replace(a.report)
    log.info("[REPORT SAVED] %s",a.report)
