from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ask import connect, load_assistant

bot = load_assistant()


def ok(q):
    a = bot.ask(q)
    assert a["status"] == "ok", a
    return a


def test_accents_do_not_matter():
    assert ok("Doanh thu miền Bắc quý 2")["sql"] == ok("doanh thu mien bac quy 2")["sql"]


def test_plural_marker_is_not_the_cac_metric():
    assert ok("Doanh thu của các kênh")["understood"].startswith("Doanh thu ·")
    assert ok("doanh thu cac kenh")["understood"].startswith("Doanh thu ·")
    assert ok("CAC theo kênh")["understood"].startswith("CAC ·")
    assert ok("cac theo kenh")["understood"].startswith("CAC ·")


def test_electronic_wallet_is_not_electronics():
    assert "ví điện tử" in ok("Tỷ lệ hủy của ví điện tử")["understood"]


@pytest.mark.parametrize("q", [
    "Doanh thu Lazada", "Doanh thu không tính miền Nam", "Doanh thu năm 2024", "Doanh thu tháng 13",
    "Doanh thu tháng 0", "Lợi nhuận theo kênh", "Doanh thu trên 5 triệu", "Doanh thu tháng 1 và tháng 3",
    "Doanh thu; DROP TABLE orders", "doanh thu' OR 1=1 --", "", "???"])
def test_declines_instead_of_guessing(q):
    assert bot.ask(q)["status"] == "declined"


def test_connection_is_read_only():
    with pytest.raises(sqlite3.OperationalError):
        connect().execute("DELETE FROM orders")


def test_every_metric_runs_on_every_allowed_dimension():
    con = connect()
    for key, m in bot.model["metrics"].items():
        for d in bot.model["sources"][m["source"]]["dimensions"]:
            a = ok(f"{m['synonyms'][0]} theo {bot.model['dimensions'][d]['synonyms'][0]}")
            assert con.execute(a["sql"]).fetchall(), (key, d)
