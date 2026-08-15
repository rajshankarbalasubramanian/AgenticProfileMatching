Flow 1: Basic find
- Load JD: jd_react_senior.txt
- Query: Find me candidates with React and 3+ years experience
- Expect: John, Amy, Jane ordered by score and years

Flow 2: Compare top 3
- Query: Compare the top 3 matches side by side
- Expect: table with name, years, skills

Flow 3: Why ranking
- Query: Why did John rank higher than Jane?
- Expect: ranking_reasoning lines

Flow 4: Iterative refine
- Query: Add skill TypeScript
- Query: Find me candidates with TypeScript
- Expect: re-ranked results

Flow 5: Interview questions
- Query: Generate interview questions for resume_john
- Expect: 6-8 tailored questions
