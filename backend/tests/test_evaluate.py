from evaluate import score

def test_score():
    cases = [{"question": q, "document": "a.pdf", "page": p} for q, p in [("x", 2), ("y", 9)]]
    r = score(cases, lambda q: [{"source": "a.pdf", "page": 1}, {"source": "a.pdf", "page": 2}])
    assert (r["hit_rate"], r["mrr"], r["ranks"]) == (0.5, 0.25, [2, 0])
