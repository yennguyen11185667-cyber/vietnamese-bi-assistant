"""Copy what the browser demo needs into docs/ (served by GitHub Pages)."""
import json
from pathlib import Path
import shutil

import yaml

ROOT = Path(__file__).resolve().parents[1]
shutil.copy(ROOT / "src" / "engine.py", ROOT / "docs" / "engine.py")
shutil.copy(ROOT / "data" / "shop.db", ROOT / "docs" / "shop.db")
model = yaml.safe_load((ROOT / "semantic.yaml").read_text(encoding="utf-8"))
(ROOT / "docs" / "semantic.json").write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
print("docs/ updated")
