"""Small Bayesian linear surrogate for source-edit selection, using stdlib only."""
import math


def features(name):
    width, direction = name.split("x-")
    width = math.log2(int(width)) / 3
    forward = float(direction == "exit")
    return [1., width, forward, width*forward]


def dot(left, right):
    return sum(x*y for x, y in zip(left, right))


def choose(scores, baseline_report, remaining):
    # A forward exit usually changes a repeatedly taken backedge into a
    # fall-through. The baseline miss outcomes give this prior its sign.
    misses = [e for e in baseline_report["events"] if not e["direction_hit"]]
    taken_misses = sum(e["taken"] for e in misses)
    weights = [float(len(misses)), 0., float(len(misses)-2*taken_misses), 0.]
    covariance = [[4.*float(i == j) for j in range(4)] for i in range(4)]
    for name, score in scores.items():
        if "misses" not in score:
            continue
        x = features(name)
        cov_x = [dot(row, x) for row in covariance]
        denominator = 1. + dot(x, cov_x)
        residual = score["misses"] - dot(weights, x)
        weights = [w + v * residual/denominator for w,v in zip(weights,cov_x)]
        covariance = [[c - cov_x[i]*cov_x[j]/denominator for j,c in enumerate(row)]
                      for i,row in enumerate(covariance)]
    predictions = {}
    for name in remaining:
        x = features(name)
        mean = dot(weights,x)
        uncertainty = math.sqrt(max(0.,dot(x,[dot(row,x) for row in covariance])))
        predictions[name] = dict(mean=mean, uncertainty=uncertainty, acquisition=mean-uncertainty)
    edit = min(remaining, key=lambda name:predictions[name]["acquisition"])
    return dict(edit=edit, predictions=predictions, baseline_taken_misses=taken_misses,
                reason="Lowest predicted miss count minus one posterior standard deviation.")
