"""Ask from the command line:  python src/ask.py "Doanh thu quý 2 theo kênh" """
from pathlib import Path
import sqlite3
import sys

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from engine import Assistant

ROOT = Path(__file__).resolve().parents[1]


def connect():
    """Read-only connection: even a bug cannot change the data."""
    return sqlite3.connect(f"{(ROOT / 'data' / 'shop.db').as_uri()}?mode=ro", uri=True)


def load_assistant():
    return Assistant(yaml.safe_load((ROOT / "semantic.yaml").read_text(encoding="utf-8")))


if __name__ == "__main__":
    answer = load_assistant().ask(" ".join(sys.argv[1:]))
    if answer["status"] != "ok":
        print("Chưa trả lời được:", answer["message"])
    else:
        cur = connect().execute(answer["sql"])
        print("Mình hiểu là:", answer["understood"])
        print(" | ".join(c[0] for c in cur.description))
        for row in cur:
            print(" | ".join(f"{v:,.3f}" if isinstance(v, float) else str(v) for v in row))
        print("\nSQL:\n" + answer["sql"])
