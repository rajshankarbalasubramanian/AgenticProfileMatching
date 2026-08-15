# rag_search.py
import json
from pathlib import Path
from typing import List, Dict, Any

BASE_DIR = Path(__file__).resolve().parent
RESUMES_DIR = BASE_DIR / "tests" / "sample_resumes"

def list_resume_files():
    if not RESUMES_DIR.exists():
        return []
    return [p for p in RESUMES_DIR.iterdir() if p.suffix.lower() == ".json"]

def load_resume_file(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def simple_text_score(text: str, query: str) -> float:
    qtokens = [t.strip().lower() for t in query.split() if t.strip()]
    text_lower = text.lower()
    score = 0.0
    for t in qtokens:
        if t in text_lower:
            score += 1.0
    return score

def rag_search(query: str, top_k: int = 10) -> List[Dict[str, Any]]:
    results = []
    for p in list_resume_files():
        meta = load_resume_file(p)
        text = json.dumps(meta)
        score = simple_text_score(text, query)
        results.append({"id": meta.get("id", p.stem), "score": score, "meta": meta})
    results.sort(key=lambda r: (r["score"], r["meta"].get("years_experience", 0)), reverse=True)
    return results[:top_k]

if __name__ == "__main__":
    print(rag_search("React TypeScript 3 years", top_k=5))
