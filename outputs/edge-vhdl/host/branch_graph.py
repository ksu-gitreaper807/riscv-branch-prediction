"""Explain bimodal predictor decisions and compare observed paths from the same ELF."""
import argparse
import json
from pathlib import Path


def train(state, taken):
    return min(3, state + 1) if taken else max(0, state - 1)


def correct_states(taken):
    return [2, 3] if taken else [0, 1]


def annotate(report):
    """Find the optimal initial table for this fixed trace, including table aliases."""
    entries = report["predictor"]["entries"]
    losses = [[0] * 4 for _ in range(entries)]
    states = [list(range(4)) for _ in range(entries)]
    used = set()
    for event in report["events"]:
        idx, taken = event["table_index"], event["taken"]
        used.add(idx)
        event["pre_states_that_predict_actual"] = correct_states(taken)
        for initial, before in enumerate(states[idx]):
            losses[idx][initial] += int((before >= 2) != taken)
            states[idx][initial] = train(before, taken)
    slots = {}
    minimum = 0
    for idx in sorted(used):
        best = min(losses[idx])
        minimum += best
        slots[str(idx)] = {
            "misses_by_initial_state_0_to_3": losses[idx],
            "best_initial_states": [i for i, misses in enumerate(losses[idx]) if misses == best],
        }
    return {"scope": "Hindsight replay of the same outcomes; only the initial counter values vary.",
            "minimum_misses": minimum, "used_slots": slots, "unused_slots": "any state"}


def build_graph(named_reports):
    first = named_reports[0][1]
    config = first["predictor"]
    elf = first["workload"]["elf_sha256"]
    if config != dict(kind="bimodal", entries=64, counter_bits=2, initial_state=1):
        raise ValueError("Expected the EDGE 64-entry, two-bit, weakly-not-taken predictor")
    tables, table_ids = [], {}

    def table_id(table):
        key = tuple(table)
        if key not in table_ids:
            table_ids[key] = len(tables)
            tables.append(list(key))
        return table_ids[key]

    def node(depth, table, misses):
        return dict(step=depth, table_id=table_id(table), cumulative_misses=misses,
                    next_decisions={}, completed_runs=[])

    initial = [config["initial_state"]] * config["entries"]
    nodes = [node(0, initial, 0)]
    runs = []
    for name, report in named_reports:
        if report["workload"]["elf_sha256"] != elf or report["predictor"] != config:
            raise ValueError("Compare runs of one ELF with identical predictor configuration")
        if report["workload"].get("program_passed") is not True:
            raise ValueError("A completed, passing workload is required for path ranking")
        table = initial.copy()
        parent, misses = 0, 0
        for step, event in enumerate(report["events"], 1):
            pc, taken = event["pc"], event["taken"]
            idx = (int(pc, 16) >> 2) % len(table)
            before = table[idx]
            prediction = before >= 2
            after = train(before, taken)
            if (type(taken) is not bool or
                (step-1, idx, before, after, prediction, prediction == taken) !=
                (event["sequence"], event["table_index"], event["state_before"], event["state_after"],
                 event["predicted_taken"], event["hit"])):
                raise ValueError(f"{name}, step {step}: event contradicts reconstructed table")
            decisions = nodes[parent]["next_decisions"]
            if pc not in decisions:
                choices = {}
                for outcome in (False, True):
                    choices["taken" if outcome else "not_taken"] = dict(
                        pre_states_that_hit=correct_states(outcome),
                        miss_cost=int(prediction != outcome),
                        slot_after=train(before, outcome), observed_child=None)
                decisions[pc] = dict(table_index=idx, state_before=before, predicted_taken=prediction,
                                     choices=choices)
            edge = decisions[pc]["choices"]["taken" if taken else "not_taken"]
            misses += edge["miss_cost"]
            table[idx] = after
            if edge["observed_child"] is None:
                edge["observed_child"] = len(nodes)
                nodes.append(node(step, table, misses))
            parent = edge["observed_child"]
        if (len(report["events"]), misses) != (report["branches"], report["misses"]):
            raise ValueError(f"{name}: totals disagree with branch events")
        run_id = len(runs)
        nodes[parent]["completed_runs"].append(run_id)
        runs.append(dict(id=run_id, name=name, origin=report["origin"], terminal_node=parent,
                         branches=nodes[parent]["step"], misses=misses))
    # Children always follow parents. Propagate the cheapest complete observed suffix.
    for current in reversed(nodes):
        costs = [0] if current["completed_runs"] else []
        for decision in current["next_decisions"].values():
            for edge in decision["choices"].values():
                child = edge["observed_child"]
                if child is not None:
                    cost = edge["miss_cost"] + nodes[child]["min_remaining_observed_misses"]
                    edge["min_misses_to_completion"] = cost
                    costs.append(cost)
        current["min_remaining_observed_misses"] = min(costs)
    minimum = nodes[0]["min_remaining_observed_misses"]
    return dict(elf_sha256=elf, predictor=config, root_node=0, clock_unit="one processed conditional branch",
                table_encoding="nodes[i].table_id indexes tables; each array is indexed by predictor slot",
                tables=tables, nodes=nodes, runs=runs, minimum_observed_misses=minimum,
                minimum_run_ids=[r["id"] for r in runs if r["misses"] == minimum])


def enrich(report):
    report["branch_graph"] = build_graph([("this report", report)])
    report["optimal_initial_table_for_this_trace"] = annotate(report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    inputs = [(str(p), json.loads(p.read_text())) for p in args.reports]
    result = enrich(inputs[0][1]) if len(inputs) == 1 else build_graph(inputs)
    if args.out.resolve() in {p.resolve() for p in args.reports}:
        parser.error("Choose a separate output file to preserve the input reports")
    args.out.write_text(json.dumps(result, indent=2)+"\n")
