"""Mesure la recherche : la page attendue figure-t-elle parmi les passages retrouvés ?"""
import json, sys
from app import rag

def score(cases, retrieve):
    ranks = []
    for case in cases:
        found = [(p["source"], p["page"]) for p in retrieve(case["question"])]
        target = (case["document"], case["page"])
        ranks.append(found.index(target) + 1 if target in found else 0)
    n = len(ranks)
    return {"questions": n, "hit_rate": sum(r > 0 for r in ranks) / n,
            "mrr": sum(1 / r for r in ranks if r) / n, "ranks": ranks}

if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "eval/questions.json", encoding="utf-8") as f:
        cases = json.load(f)
    if any(c["document"] == "mon_cours.pdf" for c in cases):
        sys.exit("Remplacez d'abord les exemples de eval/questions.json par vos questions.")
    result = score(cases, rag.retrieve)
    for case, rank in zip(cases, result["ranks"]):
        print(f"{'OK ' if rank else 'RATÉ'} rang={rank} {case['question']}")
    print(f"\nPage retrouvée : {result['hit_rate']:.0%} sur {result['questions']} questions ; MRR : {result['mrr']:.2f}")
