from rag_search import rag_search

def test_rag_search_returns_list():
    res = rag_search("React", top_k=5)
    assert isinstance(res, list)
    assert len(res) <= 5

def test_rag_search_scores_nonnegative():
    res = rag_search("React", top_k=5)
    for r in res:
        assert r["score"] >= 0
