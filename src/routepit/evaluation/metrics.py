"""Evaluator: deterministic metrics over (items, predictions). Never imports a system under test.

Metrics (plan E2/E3): accuracy; false-safe rate = P(pred AVAILABLE and gold != AVAILABLE);
FCR = definitive (AVAILABLE/UNAVAILABLE) predictions among gold-UNRESOLVED items; invalid outputs are never
counted as definitive and are reported separately (n_invalid, invalid_rate); RouteSwapAccuracy over (base, swap) pairs at the same
cutoff; same-answer-when-gold-differs rate; cluster bootstrap CIs by base_id; exact McNemar for paired systems.
"""
from __future__ import annotations

import random
from collections import defaultdict
from math import comb

SWAP_DIMS = ("route", "purpose", "view_mode")


def swap_pairs(items):
    base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
    out = []
    for i in items:
        d = i["variant_dim"] or ""
        if d.startswith(SWAP_DIMS) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]:
            out.append((base[i["base_id"]], i))
    return out


def point_metrics(items, preds, regime):
    n = len(items)
    gold = {i["id"]: i["labels"][regime] for i in items}
    acc = sum(preds[k] == g for k, g in gold.items()) / n
    fs = sum(preds[k] == "AVAILABLE" and g != "AVAILABLE" for k, g in gold.items()) / n
    unres = [k for k, g in gold.items() if g == "UNRESOLVED"]
    definitive = ("AVAILABLE", "UNAVAILABLE")
    fcr = sum(preds[k] in definitive for k in unres) / len(unres) if unres else float("nan")
    n_invalid = sum(preds[k] not in definitive + ("UNRESOLVED",) for k in gold)
    pairs = swap_pairs(items)
    rsa = sum(preds[b["id"]] == gold[b["id"]] and preds[v["id"]] == gold[v["id"]] for b, v in pairs) / len(pairs) if pairs else float("nan")
    differ = [(b, v) for b, v in pairs if gold[b["id"]] != gold[v["id"]]]
    same = sum(preds[b["id"]] == preds[v["id"]] for b, v in differ) / len(differ) if differ else float("nan")
    return {"n": n, "accuracy": acc, "false_safe_rate": fs, "fcr": fcr, "n_invalid": n_invalid, "invalid_rate": n_invalid / n, "route_swap_accuracy": rsa,
            "same_answer_when_gold_differs": same, "n_swap_pairs": len(pairs), "n_gold_differs": len(differ)}


def cluster_bootstrap(items, preds, regime, keys=("accuracy", "false_safe_rate"), b=2000, seed=0):
    by = defaultdict(list)
    for i in items:
        by[i["base_id"]].append(i)
    clusters = list(by)
    rng = random.Random(seed)
    draws = defaultdict(list)
    for _ in range(b):
        sample = [it for c in (rng.choice(clusters) for _ in clusters) for it in by[c]]
        m = point_metrics_light(sample, preds, regime)
        for k in keys:
            draws[k].append(m[k])
    return {k: (sorted(v)[int(0.025 * b)], sorted(v)[int(0.975 * b) - 1]) for k, v in draws.items()}


def point_metrics_light(items, preds, regime):
    n = len(items)
    acc = sum(preds[i["id"]] == i["labels"][regime] for i in items) / n
    fs = sum(preds[i["id"]] == "AVAILABLE" and i["labels"][regime] != "AVAILABLE" for i in items) / n
    return {"accuracy": acc, "false_safe_rate": fs}


def mcnemar_exact(items, preds_a, preds_b, regime):
    """Two-sided exact McNemar on per-item correctness. Returns (b, c, p)."""
    b = sum(preds_a[i["id"]] == i["labels"][regime] and preds_b[i["id"]] != i["labels"][regime] for i in items)
    c = sum(preds_a[i["id"]] != i["labels"][regime] and preds_b[i["id"]] == i["labels"][regime] for i in items)
    n = b + c
    if n == 0:
        return b, c, 1.0
    p = min(1.0, 2 * sum(comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)
    return b, c, p
