"""Router accuracy evaluation.

Tests whether the intent router correctly assigns 63 labeled dairy queries
to their ground-truth specialist module (A–I).

Run from DairyBot-main:
    python eval/eval_router.py
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataset import ROUTER_QUERIES
from router import route
from utils import get_embedder


def run() -> float:
    print("Loading embedding model (first run ~30 s)...")
    embedder = get_embedder()

    correct = 0
    total   = len(ROUTER_QUERIES)
    per_mod: dict[str, list[bool]] = {}
    wrong:   list[tuple] = []

    for query, expected in ROUTER_QUERIES:
        decision = route(query, embedder=embedder)
        hit = decision.module_id == expected
        correct += hit
        per_mod.setdefault(expected, []).append(hit)
        if not hit:
            wrong.append((query, expected, decision.module_id,
                          decision.method, round(decision.confidence, 3)))

    sep = "=" * 55
    print(f"\n{sep}")
    print("  ROUTER ACCURACY EVALUATION")
    print(sep)
    print(f"  Queries evaluated : {total}  (7 per module × 9 modules)")
    print(f"  Overall accuracy  : {correct}/{total}  ({100*correct/total:.1f}%)")
    print("\n  Per-module breakdown:")
    for mod in sorted(per_mod):
        hits = sum(per_mod[mod])
        n    = len(per_mod[mod])
        bar  = "#" * hits + "-" * (n - hits)
        print(f"    Module {mod}  [{bar}]  {hits}/{n}  ({100*hits/n:.0f}%)")

    if wrong:
        print(f"\n  Misrouted queries ({len(wrong)}):")
        for q, exp, got, method, conf in wrong:
            print(f"    Expected {exp} -> Got {got}  [{method}, conf={conf}]")
            print(f"      \"{q[:75]}\"")

    print(sep)
    return correct / total


if __name__ == "__main__":
    run()
