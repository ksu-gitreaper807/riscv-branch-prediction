"""Profile per-PC outcome periods on one run, then predict a separate trace.

The model is specialized to this workload. Reset the phase on every program
invocation. Scoring uses only the current PC and visit count for prediction.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path


def profile(events):
    visits = defaultdict(list)
    for event in events:
        visits[event["pc"]].append(event["taken"])
    model = {}
    for pc, outcomes in visits.items():
        for period in range(1, len(outcomes) + 1):
            if len(outcomes) % period == 0 and outcomes == outcomes[:period] * (len(outcomes) // period):
                model[pc] = outcomes[:period]
                break
    return model


def score(model, events):
    visits = defaultdict(int)
    result = []
    for event in events:
        pc = event["pc"]
        pattern = model.get(pc, [False])
        phase = visits[pc] % len(pattern)
        predicted = pattern[phase]
        visits[pc] += 1
        result.append(dict(pc=pc, phase=phase, predicted_taken=predicted, taken=event["taken"],
                           miss=predicted != event["taken"]))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training_report", type=Path)
    parser.add_argument("test_trace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    training = json.loads(args.training_report.read_text())
    test = json.loads(args.test_trace.read_text())
    model = profile(training["events"])
    events = score(model, test["events"])
    report = dict(origin="Host-side periodic predictor replay", model=model, branches=len(events),
                  misses=sum(e["miss"] for e in events), events=events)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['misses']} misses / {len(events)} branches")
