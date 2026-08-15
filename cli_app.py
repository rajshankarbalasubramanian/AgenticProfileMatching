# cli_app.py
import argparse
from matching_agent import MatchingAgent
import sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jd", help="Path to job description file", required=True)
    args = parser.parse_args()

    with open(args.jd, "r", encoding="utf-8") as f:
        jd_text = f.read()

    agent = MatchingAgent()
    agent.load_jd(jd_text)
    agent.run_full_pipeline()
    print("Agent: Pipeline complete. You can now ask queries.")
    while True:
        try:
            q = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            sys.exit(0)
        if q.lower() in ("exit","quit"):
            break
        resp = agent.query(q)
        print("Agent:", resp)

if __name__ == "__main__":
    main()
