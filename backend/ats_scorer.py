"""Transparent keyword coverage with stable ordering and extractive edits only."""
import re
from collections import Counter
from .parser import jd_text, parse_resume

STOP = set("""a an and are as at be by can for from have in into is it of on or our
requirements required responsibilities role skills the their this to using we will with
work working you your years experience job preferred candidate seeking knowledge strong
team ability must qualifications minimum including proficiency""".split())
VERBS = set("analyzed automated built created delivered designed developed improved implemented led maintained optimized reduced shipped tested wrote".split())


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+(?:[.+#-][a-z0-9]+)*[+#]*", text.casefold())
            if t not in STOP and not t.isdigit()]


def analyze(tex, jd):
    parsed = parse_resume(tex)
    demand = Counter(tokens(jd_text(jd)))
    if not demand:
        raise ValueError("Enter a job description with at least one searchable term.")
    resume = set(tokens(" ".join(t for group in parsed["sections"].values() for t in group)))
    if not resume:
        raise ValueError("Enter resume content inside the document body.")
    priority = sorted(demand, key=lambda term: (-demand[term], term))
    matched = [term for term in priority if term in resume]
    missing = [term for term in priority if term not in resume][:12]
    bullets = parsed["bullets"]
    def has_verb(b):
        words = b["text"].lower().split()
        return bool(words and words[0] in VERBS)
    coverage = sum(map(has_verb, bullets)) / len(bullets) if bullets else 0
    overlap = sum(demand[t] for t in matched) / sum(demand.values())
    score = round(100 * overlap * (0.9 + 0.1 * coverage))
    edits = []
    suggestions = []
    lines = tex.splitlines(keepends=True)
    # Only move complete single-line leaves in an explicit flat list.
    # Skip whole groups with continuations, nested environments or mixed markup.
    groups = re.finditer(
        r"(?m)^[ \t]*(?:\\begin\{itemize\}|\\resumeItemListStart)[ \t]*\r?\n"
        r"((?:[ \t]*\\(?:item\b|resumeItem\b)[^\r\n]*\r?\n)+)"
        r"[ \t]*(?:\\end\{itemize\}|\\resumeItemListEnd)[ \t]*\r?$", tex)
    by_line = {b["line"]: b for b in bullets}
    for group in groups:
        first = tex.count("\n", 0, group.start(1)) + 1
        nums = list(range(first, first + group[1].count("\n")))
        if any(n not in by_line for n in nums):
            continue
        # Treat only simple text bullets as movable; preserve arbitrary TeX verbatim.
        if any(not re.fullmatch(r"\s*\\(?:item\s+[^\\{}%\r\n]+|resumeItem\{[^\\{}%\r\n]+\})\s*",
                                lines[n-1]) for n in nums):
            continue
        ordered = sorted(nums, key=lambda n: -sum(demand[t] for t in set(tokens(by_line[n]["text"]))))
        original = [lines[n-1] for n in ordered]
        for dest, src, raw in zip(nums, ordered, original):
            lines[dest-1] = raw
            if dest != src:
                edits.append({**by_line[src], "to_line": dest})
    for b in bullets:
        if not has_verb(b):
            suggestions.append({**b, "advice": "Clarify your own contribution with an accurate action verb."})
    return {**parsed, "score": score, "action_verb_coverage": round(coverage * 100),
            "matched_keywords": matched, "missing_keywords": missing,
            "suggestions": suggestions, "moves": edits, "tailored_tex": "".join(lines)}
