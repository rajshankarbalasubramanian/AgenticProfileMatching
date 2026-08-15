# matching_agent.py
import time
from typing import List, Dict, Any, Callable
from tools import extract_requirements, rag_search, load_resume, compare_candidates, generate_interview_questions

# --- Simple graph primitives for demo ---
class Node:
    def __init__(self, name: str, func: Callable[..., Any]):
        self.name = name
        self.func = func
        self.next = None

    def set_next(self, node):
        self.next = node

    def run(self, state):
        state['last_action'] = self.name
        return self.func(state)

class Graph:
    def __init__(self, start: Node):
        self.start = start

    def run(self, state):
        node = self.start
        while node:
            node.run(state)
            node = node.next

# --- Node functions ---
def parse_jd_node(state):
    jd = state.get("job_description_raw", "")
    state["conversation_history"].append({"role":"agent","text":"Parsing JD", "ts":time.time()})
    state["parsed_jd"] = jd
    return state

def extract_requirements_node(state):
    jd = state.get("parsed_jd", "")
    reqs = extract_requirements(jd)
    state["requirements"] = reqs
    state["conversation_history"].append({"role":"agent","text":"Extracted requirements", "ts":time.time()})
    return state

def search_resumes_node(state):
    must = state.get("requirements", {}).get("must_have", [])
    query = " ".join(must) if must else state.get("job_description_raw","")
    results = rag_search(query, top_k=100)
    index = []
    for r in results:
        meta = r["meta"]
        index.append({
            "id": r.get("id", r.get("meta", {}).get("id", "")),
            "name": meta.get("name"),
            "score": r.get("score", 0.0),
            "years": meta.get("years_experience", 0),
            "skills": meta.get("skills", [])
        })
    state["candidate_index"] = index
    state["conversation_history"].append({"role":"agent","text":f"Found {len(index)} candidates", "ts":time.time()})
    return state

def rank_candidates_node(state):
    must_skills = []
    for m in state.get("requirements", {}).get("must_have", []):
        for token in ["react","python","aws","node","typescript","sql","spark","ml","docker"]:
            if token in m.lower() and token not in must_skills:
                must_skills.append(token)
    nice_skills = []
    for n in state.get("requirements", {}).get("nice_to_have", []):
        for token in ["react","python","aws","node","typescript","sql","spark","ml","docker"]:
            if token in n.lower() and token not in nice_skills:
                nice_skills.append(token)

    ranked = []
    for c in state.get("candidate_index", []):
        skillset = [s.lower() for s in c.get("skills",[])]
        match_count = sum(1 for s in must_skills if s in skillset)
        nice_count = sum(1 for s in nice_skills if s in skillset)
        years = c.get("years", 0)
        score = match_count * 2.0 + nice_count * 0.5 + min(years,10) * 0.1 + c.get("score",0)
        c["computed_score"] = round(score, 3)
        ranked.append(c)
    ranked.sort(key=lambda x: x["computed_score"], reverse=True)
    state["shortlist"] = [c["id"] for c in ranked[:10]]
    state["ranking_reasoning"] = {c["id"]: f"score={c['computed_score']}, skills={c['skills']}, years={c['years']}" for c in ranked}
    state["conversation_history"].append({"role":"agent","text":"Ranked candidates", "ts":time.time()})
    return state

def generate_report_node(state):
    reports = {}
    for cid in state.get("shortlist", []):
        r = load_resume(cid)
        reports[cid] = {
            "name": r.get("name"),
            "strengths": [s for s in r.get("skills", [])][:5],
            "gaps": [],
            "recommendation": "screen" if r.get("years_experience",0) >= 2 else "consider"
        }
    state["explainability_reports"] = reports
    state["conversation_history"].append({"role":"agent","text":"Generated reports", "ts":time.time()})
    return state

def human_feedback_node(state):
    state["conversation_history"].append({"role":"agent","text":"Awaiting human feedback", "ts":time.time()})
    return state

# --- Build graph ---
def build_graph():
    n1 = Node("Parse JD", parse_jd_node)
    n2 = Node("Extract Requirements", extract_requirements_node)
    n3 = Node("Search Resumes", search_resumes_node)
    n4 = Node("Rank Candidates", rank_candidates_node)
    n5 = Node("Generate Report", generate_report_node)
    n6 = Node("Human Feedback Loop", human_feedback_node)

    n1.set_next(n2)
    n2.set_next(n3)
    n3.set_next(n4)
    n4.set_next(n5)
    n5.set_next(n6)
    return Graph(n1)

# --- Agent class for interactive use ---
class MatchingAgent:
    def __init__(self):
        self.state = {
            "conversation_history": [],
            "job_description_raw": "",
            "requirements": {},
            "candidate_index": [],
            "shortlist": [],
            "ranking_reasoning": {},
            "screening_rounds": [],
            "user_preferences": {},
            "explainability_reports": {}
        }
        self.graph = build_graph()

    def load_jd(self, jd_text: str):
        self.state["job_description_raw"] = jd_text
        self.state["conversation_history"].append({"role":"user","text":"Uploaded JD", "ts":time.time()})

    def run_full_pipeline(self):
        self.graph.run(self.state)

    # Interactive commands
    def query(self, text: str) -> str:
        self.state["conversation_history"].append({"role":"user","text":text, "ts":time.time()})
        t = text.lower()

        # Find / filter
        if "find me candidates" in t or "find candidates" in t or "react" in t:
            skills = []
            years = None
            if "react" in t:
                skills.append("react")
            import re
            m = re.search(r"(\d+)\+?\s*years", t)
            if m:
                years = int(m.group(1))
            filtered = []
            for c in self.state.get("candidate_index", []):
                skillset = [s.lower() for s in c.get("skills",[])]
                if all(s in skillset for s in skills) and (years is None or c.get("years",0) >= years):
                    filtered.append(c)
            filtered.sort(key=lambda x: x.get("computed_score",0), reverse=True)
            top = filtered[:10]
            self.state["conversation_history"].append({"role":"agent","text":f"Returning {len(top)} matches", "ts":time.time()})
            if not top:
                return "No matches found with the requested filters."
            return "\n".join([f"{c.get('name','-')} ({c.get('id','-')}) - score {c.get('computed_score')}" for c in top])

        # Compare
        elif t.startswith("compare"):
            import re
            m = re.search(r"top\s*(\d+)", t)
            n = int(m.group(1)) if m else 3
            top_ids = self.state.get("shortlist", [])[:n]
            if not top_ids:
                return "Shortlist is empty. Run the pipeline or load a JD first."
            comp = compare_candidates(top_ids)
            lines = []
            for r in comp["comparison"]:
                lines.append(f"{r['name']} | years:{r['years']} | skills:{r['skills']}")
            return "\n".join(lines)

        # Why explanation
        elif t.startswith("why") or "why did" in t:
            # use original text for name detection
            words = text.split()
            names = [w.strip("?,.") for w in words if w.istitle()]
            reasons = []
            for name in names:
                for c in self.state.get("candidate_index", []):
                    if c.get("name","").lower().startswith(name.lower()):
                        reasons.append(f"{c['name']}: {self.state['ranking_reasoning'].get(c['id'],'no reasoning')}")
            return "\n".join(reasons) if reasons else "I couldn't find those names in the index."

        # Iterative refinement
        elif "adjust" in t or "refine" in t or "remove" in t or "add" in t:
            if "min years" in t or "min experience" in t:
                import re
                m = re.search(r"(\d+)", t)
                if m:
                    self.state["user_preferences"]["min_years"] = int(m.group(1))
            if "add skill" in t:
                skill = text.split("add skill")[-1].strip()
                self.state["requirements"].setdefault("must_have", []).append(skill)
            rank_candidates_node(self.state)
            return "Requirements updated and candidates re-ranked."

        # Interview questions
        elif "interview questions" in t or t.startswith("generate interview"):
            parts = text.split()
            cid_candidate = parts[-1]
            # try direct id match
            candidate_id = None
            for c in self.state.get("candidate_index", []):
                if c.get("id") == cid_candidate or c.get("name","").lower().startswith(cid_candidate.lower()):
                    candidate_id = c.get("id")
                    break
            if not candidate_id:
                candidate_id = cid_candidate
            qs = generate_interview_questions(candidate_id)
            return "\n".join(qs)

        else:
            return "I didn't understand that command. Try: 'Find me candidates with React and 3+ years experience', 'Compare the top 3 matches', 'Why did John rank higher than Jane?', or 'Adjust min years to 5'."

# --- If run as script, provide a simple demo ---
if __name__ == "__main__":
    agent = MatchingAgent()
    with open("tests/sample_jds/jd_react_senior.txt","r",encoding="utf-8") as f:
        jd = f.read()
    agent.load_jd(jd)
    agent.run_full_pipeline()
    print("Top shortlist:", agent.state["shortlist"][:5])
    print(agent.query("Find me candidates with React and 3+ years experience"))
