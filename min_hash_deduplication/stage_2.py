import re
from collections import defaultdict

SCORE_CUTOFF = 0.99
MAX_PER_PROBLEM = 2

PROBLEMS = {
    "p1": {"question": "What is 12*3+4?", "truth": "40"},
    "p2": {"question": "What is 15+27-10?", "truth": "32"},
}

TRACES = [
    {"id": "t1", "problem": "p1", "steps": ["12*3=36", "36+4=40"], "answer": "40"},
    {"id": "t2", "problem": "p1", "steps": ["12*3=34", "34+4=38"], "answer": "38"},
    {"id": "t3", "problem": "p1", "steps": ["12*3=35", "35+5=40"], "answer": "40"},
    {"id": "t4", "problem": "p2", "steps": ["15+27=42", "42-10=32"], "answer": "32"},
    {"id": "t5", "problem": "p2", "steps": ["27+15=42", "42-10=32"], "answer": "32"},
    {"id": "t6", "problem": "p2", "steps": ["15+27=42", "42-10=32", "so the result is 32"], "answer": "32"},
]

ARITH = re.compile(r"(\d+)\s*([+\-*])\s*(\d+)\s*=\s*(\d+)")
OPS = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b}


def answer_check(trace, truth):
    return trace["answer"].strip() == truth.strip()


def llm_verify(question, steps):
    # Stub for the real LLM call. Swap this body for an API request that sends
    # the question and steps and parses back a score and the first bad step.
    bad = None
    ok = 0
    for i, step in enumerate(steps):
        m = ARITH.search(step)
        if m is None:
            ok += 1
            continue
        a, op, b, c = int(m[1]), m[2], int(m[3]), int(m[4])
        if OPS[op](a, b) == c:
            ok += 1
        elif bad is None:
            bad = i
    return {"score": ok / len(steps), "first_bad_step": bad}


def filter_traces(traces, problems):
    passed = []
    log = []

    for t in traces:
        p = problems[t["problem"]]

        if not answer_check(t, p["truth"]):
            log.append((t["id"], "wrong_answer", None))
            continue

        verdict = llm_verify(p["question"], t["steps"])
        if verdict["score"] < SCORE_CUTOFF:
            log.append((t["id"], "bad_step", verdict["first_bad_step"]))
            continue

        t = {**t, "score": verdict["score"]}
        passed.append(t)

    by_problem = defaultdict(list)
    for t in passed:
        by_problem[t["problem"]].append(t)

    kept = []
    for pid, group in by_problem.items():
        group.sort(key=lambda t: (-t["score"], len(t["steps"])))
        kept.extend(group[:MAX_PER_PROBLEM])
        for t in group[MAX_PER_PROBLEM:]:
            log.append((t["id"], "capped", None))

    return kept, log


if __name__ == "__main__":
    kept, log = filter_traces(TRACES, PROBLEMS)

    print(f"input traces: {len(TRACES)}")
    print(f"kept traces : {len(kept)} -> {[t['id'] for t in kept]}")
    print("rejected (id, reason, first_bad_step):")
    for row in log:
        print(" ", row)
