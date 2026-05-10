"""Master evaluation runner.

Runs all three evaluations in sequence and prints a combined summary
with CV-ready metric lines.

Run from DairyBot-main:
    python eval/run_all.py

Prerequisites for RAGAS:
    pip install ragas langchain-openai
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_router    import run as run_router
from eval_retrieval import run as run_retrieval
from eval_ragas     import run as run_ragas

SEP = "=" * 60


def main():
    print(f"\n{SEP}")
    print("  LACTARA — FULL EVALUATION SUITE")
    print("  Router Accuracy · Retrieval Hit-Rate · RAGAS")
    print(SEP + "\n")

    router_acc       = run_router()
    retrieval_hit5   = run_retrieval()
    ragas_scores     = run_ragas()

    print(f"\n{SEP}")
    print("  FINAL SUMMARY — COPY THESE NUMBERS FOR YOUR CV")
    print(SEP)
    print(f"  Router accuracy (63 queries, 9 modules)  :  {100*router_acc:.1f}%")
    print(f"  Retrieval hit@5 (27 queries, 9 modules)  :  {100*retrieval_hit5:.1f}%")
    if ragas_scores:
        print(f"  RAGAS Faithfulness  (18 queries)         :  {ragas_scores['faithfulness']:.3f}")
        print(f"  RAGAS Answer Relevancy (18 queries)      :  {ragas_scores['answer_relevancy']:.3f}")
    print(SEP)

    print("\n  Suggested CV line (fill in your actual numbers):")
    faith = ragas_scores['faithfulness']   if ragas_scores else 0
    relev = ragas_scores['answer_relevancy'] if ragas_scores else 0
    print(f"\n  \"Evaluated pipeline on 63 labeled queries across 9 modules;")
    print(f"   achieved {100*router_acc:.0f}% routing accuracy, {100*retrieval_hit5:.0f}% retrieval")
    print(f"   hit@5, and RAGAS faithfulness of {faith:.2f} / answer")
    print(f"   relevancy of {relev:.2f} on 18 held-out questions.\"")
    print()


if __name__ == "__main__":
    main()
