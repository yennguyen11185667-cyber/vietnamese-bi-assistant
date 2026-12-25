"""Score the assistant against hand-written SQL answers.

  correct          right numbers, or rightly declined
  wrong_number     returned a number that is not the gold answer (the dangerous case)
  should_decline   answered something it had no basis for (also dangerous)
  over_cautious    declined a question it could have answered (annoying, but safe)

Usage: python eval/evaluate.py dev|test [output.json]
"""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from ask import connect, load_assistant


def canon(rows):
    return sorted([tuple(round(v, 6) if isinstance(v, float) else v for v in
                         ((float(x) if isinstance(x, (int, float)) else x) for x in r)) for r in rows], key=repr)


def same(a, b):
    a, b = canon(a), canon(b)
    if len(a) != len(b):
        return False
    for ra, rb in zip(a, b):
        if len(ra) != len(rb):
            return False
        for x, y in zip(ra, rb):
            if isinstance(x, float) and isinstance(y, float):
                if abs(x - y) > 1e-6 * max(1, abs(y)):
                    return False
            elif x != y:
                return False
    return True


def evaluate(name):
    con, bot = connect(), load_assistant()
    con.executescript((HERE / "gold_views.sql").read_text(encoding="utf-8"))
    out = []
    for item in json.loads((HERE / f"{name}.json").read_text(encoding="utf-8")):
        ans, gold = bot.ask(item["question"]), item["gold_sql"]
        if gold is None:
            result = "correct" if ans["status"] == "declined" else "should_decline"
        elif ans["status"] == "declined":
            result = "over_cautious"
        else:
            result = "correct" if same(con.execute(ans["sql"]).fetchall(), con.execute(gold).fetchall()) else "wrong_number"
        out.append({"question": item["question"], "result": result,
                    "detail": ans.get("message") or ans.get("understood")})
    return out


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "test"
    rows = evaluate(name)
    count = Counter(r["result"] for r in rows)
    for r in rows:
        if r["result"] != "correct":
            print(f"[{r['result']}] {r['question']}\n    {r['detail']}")
    print(f"{name}: {count['correct']}/{len(rows)} correct |", dict(count))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps({"summary": dict(count), "questions": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
