# tools.py
import os
import json
from typing import List, Dict, Any
from pathlib import Path
from rag_search import rag_search

BASE_DIR = Path(__file__).resolve().parent
RESUMES_DIR = BASE_DIR / "tests" / "sample_resumes"

def list_resumes() -> List[str]:
    return [p.stem for p in RESUMES_DIR.glob("*.json")]

def load_resume(resume_id: str) -> Dict[str, Any]:
    path = RESUMES_DIR / f"{resume_id}.json"
    if not path.exists():
        # fallback: try any file with matching stem
        for p in RESUMES_DIR.glob("*.json"):
            if p.stem == resume_id:
                path = p
                break
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def extract_requirements(jd: str) -> Dict[str, List[str]]:
    must = []
    nice = []
    for line in jd.splitlines():
        l = line.strip()
        if not l:
            continue
        low = l.lower()
        if "required" in low or "must" in low:
            must.append(l)
        elif "preferred" in low or "nice" in low:
            nice.append(l)
        else:
            if any(k in low for k in ["react", "python", "aws", "typescript", "node", "sql", "docker", "years"]):
                must.append(l)
    return {"must_have": must, "nice_to_have": nice}

def compare_candidates(candidate_ids: List[str]) -> Dict[str, Any]:
    rows = []
    for cid in candidate_ids:
        r = load_resume(cid)
        rows.append({
            "id": cid,
            "name": r.get("name"),
            "years": r.get("years_experience"),
            "skills": ", ".join(r.get("skills", [])),
            "title": r.get("title", "")
        })
    return {"comparison": rows}

def generate_interview_questions(candidate_id: str) -> List[str]:
    r = load_resume(candidate_id)
    skills = r.get("skills", [])
    questions = []
    for s in skills[:6]:
        questions.append(f"Describe a project where you used {s}. What challenges did you face and how did you solve them?")
    questions.append("Tell me about a time you had to learn a new technology quickly. How did you approach it?")
    return questions
