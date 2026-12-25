"""Vietnamese question -> governed SQL. No LLM, no API key, standard library only.

The rule that makes it trustworthy: EVERY word of the question must be accounted for.
If anything is left over, the assistant says so instead of returning a plausible number.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
import unicodedata

NUMBERS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "tu": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8,
           "chin": 9, "muoi mot": 11, "muoi hai": 12, "muoi": 10}
NUM = r"(\d{1,2}|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")"


def normalize(text: str) -> str:
    """Lower-case and strip accents, so 'Doanh thu' and 'doanh thu' without accents match."""
    # "các" (plural marker) and "CAC" (the metric) look the same without accents
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\bCAC\b", "chi so cac", re.sub(r"\b[Cc]ác\b", " ", text))
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"\bti le\b", "ty le", re.sub(r"[^a-z0-9%]+", " ", text))
    return re.sub(r"\s+", " ", text).strip()


class Declined(Exception):
    """Raised when the honest answer is 'I should not answer this'."""


@dataclass
class Query:
    metrics: list = field(default_factory=list)
    dims: list = field(default_factory=list)
    filters: dict = field(default_factory=dict)
    months: tuple | None = None
    order: str | None = None
    limit: int | None = None
    growth: bool = False
    share: bool = False


class Assistant:
    def __init__(self, model: dict):
        self.model = model
        self.year = model["data_range"]["year"]
        self.last = model["data_range"]["last_month"]

    # ---------- text handling
    def _take(self, pattern: str):
        """Find a pattern, remove it from the remaining text and return the match."""
        if not pattern:
            return None
        m = re.search(rf"(?<!\S)(?:{pattern})(?!\S)", self.rest)
        if m:
            self.rest = f"{self.rest[:m.start()]} | {self.rest[m.end():]}"
        return m

    def _take_terms(self, table: dict) -> list:
        """Match synonyms, longest first, and return the keys in the order they were asked."""
        found = {}
        pairs = sorted(((normalize(s), k) for k, syns in table.items() for s in syns), key=lambda p: -len(p[0]))
        for term, key in pairs:
            while m := self._take(re.escape(term)):
                found.setdefault(key, m.start())
        return sorted(found, key=found.get)

    @staticmethod
    def _num(s: str) -> int:
        return int(s) if s.isdigit() else NUMBERS[s]

    # ---------- parsing
    def parse(self, question: str) -> Query:
        self.rest = normalize(question)
        q = Query()
        self._growth_and_share(q)
        self._ranking(q)
        self._time(q)
        self._values(q)
        q.metrics = self._take_terms({k: m["synonyms"] for k, m in self.model["metrics"].items()})
        # A bare "đơn" only means "number of orders" when no other metric was named
        weak = {k: m["weak_synonyms"] for k, m in self.model["metrics"].items() if "weak_synonyms" in m}
        q.metrics = q.metrics or self._take_terms(weak)
        for rule in self.model["declined"]:
            if self._take("|".join(re.escape(normalize(t)) for t in sorted(rule["terms"], key=len, reverse=True))):
                raise Declined(rule["reply"])
        for d in self._take_terms({k: d["synonyms"] for k, d in self.model["dimensions"].items()}):
            if d not in q.dims:
                q.dims.append(d)
        self._leftovers()
        self._validate(q)
        return q

    def _growth_and_share(self, q):
        if self._take("tang truong|(?:so )?voi thang (?:lien )?truoc|so voi thang (?:lien )?truoc|mom"):
            self._take("so voi thang (?:lien )?truoc")
            q.growth = True
        if self._take("ty trong|co cau|chiem bao nhieu (?:phan tram|%)|chiem|dong gop"):
            self._take("bao nhieu (?:phan tram|%)|phan tram|%")
            q.share = True

    def _ranking(self, q):
        m = self._take(rf"top {NUM}")
        if m:
            q.limit, q.order = self._num(m[1]), "DESC"
        # "nhiều đơn nhất" -> "đơn nhiều nhất"
        self.rest = re.sub(r"(?<!\S)(nhieu|it|cao|thap) ((?:(?!nhat\b)\S+ ){1,3})nhat(?!\S)", r"\2\1 nhat", self.rest)
        low = self._take("(?:thap|it|kem|nho) nhat")
        high = self._take("(?:cao|nhieu|lon) nhat")
        if not high and "ban chay nhat" in self.rest:      # keep "ban chay" for the metric
            self.rest = self.rest.replace("ban chay nhat", "ban chay")
            high = True
        if low or high:
            q.order = "ASC" if low else "DESC"
            m = self._take(rf"{NUM}(?= (?:san pham|kenh|vung|thang|danh muc|mat hang))")
            q.limit = q.limit or (self._num(m[1]) if m else 1)

    def _time(self, q):
        years = [int(y) for y in re.findall(r"(?<!\S)(?:nam )?(20\d\d)(?!\S)", self.rest)]
        if any(y != self.year for y in years):
            raise Declined(f"Dữ liệu chỉ có năm {self.year}.")
        while self._take(r"(?:nam )?20\d\d"):
            pass
        if self._take(rf"(?:ngay|tuan)(?: {NUM})?"):
            raise Declined("Dữ liệu chỉ tổng hợp theo tháng và quý, chưa hỗ trợ ngày hoặc tuần.")
        # "month by month" is a grouping, not a filter
        each = "theo|tung|moi|hang|cac|theo tung"
        for dim, word in (("month", "thang"), ("quarter", "quy")):
            if self._take(rf"(?:{each}) {word}(?! {NUM}(?!\S))") or self._take(rf"{word} nao"):
                q.dims.append(dim)
        ranges = []
        if m := self._take(rf"(?:tu )?thang {NUM} (?:den|toi) (?:thang )?{NUM}"):
            ranges.append((self._num(m[1]), self._num(m[2])))
        if m := self._take(rf"{NUM} thang dau(?: nam)?"):
            ranges.append((1, self._num(m[1])))
        if m := self._take(rf"{NUM} thang (?:cuoi(?: nam)?|gan nhat|gan day|vua qua)"):
            ranges.append((self.last - self._num(m[1]) + 1, self.last))
        if self._take("nua dau nam"):
            ranges.append((1, 6))
        if self._take("nua cuoi nam"):
            ranges.append((7, 12))
        while m := self._take(rf"quy {NUM}"):
            n = self._num(m[1])
            if n > 4:
                raise Declined("Một năm chỉ có 4 quý.")
            ranges.append((3 * n - 2, 3 * n))
        while m := self._take(rf"thang {NUM}"):
            ranges.append((self._num(m[1]),) * 2)
        if len(ranges) > 1:
            raise Declined("Mỗi câu mình chỉ hỗ trợ một khoảng thời gian. Bạn thử hỏi \"theo tháng\" hoặc tách thành hai câu.")
        if ranges:
            a, b = ranges[0]
            if not 1 <= a <= b <= self.last:
                raise Declined(f"Khoảng thời gian không hợp lệ. Dữ liệu có từ tháng 1 đến tháng {self.last}/{self.year}.")
            q.months = (a, b)

    def _values(self, q):
        # "kênh organic" is one phrase: the word "kênh" there is not a request to group by channel.
        # All dimensions share one longest-first list, so "ví điện tử" beats "điện tử".
        terms = []
        for dim, d in self.model["dimensions"].items():
            prefix = "|".join(re.escape(normalize(s)) for s in sorted(d["synonyms"], key=len, reverse=True))
            terms += [(normalize(s), prefix, dim, v) for v, syns in d.get("values", {}).items() for s in syns]
        for term, prefix, dim, value in sorted(terms, key=lambda t: -len(t[0])):
            while self._take(rf"(?:(?:{prefix}) )?{re.escape(term)}"):
                if value not in q.filters.setdefault(dim, []):
                    q.filters[dim].append(value)
        for dim, found in q.filters.items():
            if len(found) > 1:                              # "Bắc và Nam" means compare them
                q.dims.append(dim)

    def _leftovers(self):
        for w in sorted(map(normalize, self.model["stopwords"]), key=len, reverse=True):
            while self._take(re.escape(w)):
                pass
        unknown = [w for w in self.rest.replace("|", " ").split() if w]
        if unknown:
            raise Declined(f"Mình chưa hiểu phần: \"{' '.join(unknown)}\". Mình không trả số khi chưa hiểu hết câu hỏi.")

    def _validate(self, q):
        metrics, dims = self.model["metrics"], self.model["dimensions"]
        if not q.metrics:
            raise Declined("Bạn muốn xem chỉ số nào? Ví dụ: doanh thu, số đơn, tỷ lệ hủy, CAC.")
        if len({metrics[m]["source"] for m in q.metrics}) > 1:
            raise Declined("Các chỉ số này lấy từ hai nguồn khác nhau. Bạn hỏi từng chỉ số một nhé.")
        allowed = self.model["sources"][metrics[q.metrics[0]]["source"]]["dimensions"]
        for d in [*q.dims, *q.filters]:
            if d not in allowed:
                raise Declined(f"{metrics[q.metrics[0]]['label']} không tách được theo {dims[d]['label'].lower()}.")
        if (q.growth or q.share) and len(q.metrics) > 1:
            raise Declined("Tăng trưởng và tỷ trọng chỉ tính cho một chỉ số mỗi lần.")
        if q.growth:
            if [d for d in q.dims if d != "month"] or q.share or q.order:
                raise Declined("Tăng trưởng hiện chỉ so sánh theo tháng.")
            q.dims = ["month"]
        if q.share:
            if not q.dims and len(q.filters) == 1:
                q.dims = list(q.filters)
            m = metrics[q.metrics[0]]
            if not m.get("additive") or len(q.dims) != 1 or q.dims[0] in m.get("not_additive_by", []):
                raise Declined("Tỷ trọng cần một chỉ số cộng dồn được và một chiều phân tích.")
        if q.order and not q.dims:
            raise Declined("Bạn muốn xếp hạng theo gì: kênh, vùng, danh mục hay sản phẩm?")
        if q.order and len(q.dims) > 1:
            raise Declined("Mình chỉ xếp hạng theo một chiều mỗi lần.")

    # ---------- SQL
    def compile(self, q: Query) -> str:
        """Only identifiers and numbers from the semantic model reach the SQL, never user text."""
        metrics, dims = self.model["metrics"], self.model["dimensions"]
        source = self.model["sources"][metrics[q.metrics[0]]["source"]]["sql"].strip()
        inner, outer = [], []
        for d, values in q.filters.items():
            cond = f"{dims[d]['expr']} IN ({', '.join(repr(v) for v in values)})"
            (outer if q.share and d in q.dims else inner).append((d, values, cond))
        where = [c for *_, c in inner]
        if q.months and not q.growth:
            where.append(f"month_no BETWEEN {q.months[0]} AND {q.months[1]}")
        cols = [f'{dims[d]["expr"]} AS "{dims[d]["label"]}"' for d in q.dims]
        labels = [metrics[m]["label"] for m in q.metrics]
        cols += [f'{metrics[m]["expr"]} AS "{l}"' for m, l in zip(q.metrics, labels)]
        sql = f"WITH src AS (\n  {source}\n)\nSELECT {', '.join(cols)}\nFROM src"
        if where:
            sql += "\nWHERE " + " AND ".join(where)
        if q.dims:
            sql += "\nGROUP BY " + ", ".join(str(i + 1) for i in range(len(q.dims)))
        first, dim = labels[0], dims[q.dims[0]]["label"] if q.dims else None
        if q.growth:
            sql = (f'WITH monthly AS (\n{sql}\n)\nSELECT * FROM (\n  SELECT "{dim}", "{first}",\n'
                   f'    1.0 * "{first}" / LAG("{first}") OVER (ORDER BY "{dim}") - 1 AS "So với tháng trước"\n  FROM monthly\n)')
            if q.months:
                sql += f'\nWHERE "{dim}" BETWEEN {q.months[0]} AND {q.months[1]}'
            return sql + f'\nORDER BY "{dim}"'
        if q.share:
            sql = (f'WITH grouped AS (\n{sql}\n)\nSELECT * FROM (\n  SELECT *, 1.0 * "{first}" / SUM("{first}") OVER () '
                   f'AS "Tỷ trọng"\n  FROM grouped\n)')
            if outer:
                sql += f'\nWHERE "{dim}" IN ({", ".join(repr(v) for v in outer[0][1])})'
        if q.dims:
            time_dims = [d for d in q.dims if d in ("month", "quarter")]
            if q.order:
                sql += f'\nORDER BY "{first}" {q.order}'
            elif time_dims:
                sql += "\nORDER BY " + ", ".join(f'"{dims[d]["label"]}"' for d in q.dims)
            else:
                sql += f'\nORDER BY "{first}" DESC'
        if q.limit:
            sql += f"\nLIMIT {q.limit}"
        return sql

    # ---------- explanation
    def explain(self, q: Query) -> str:
        metrics, dims = self.model["metrics"], self.model["dimensions"]
        parts = [" và ".join(metrics[m]["label"] for m in q.metrics)]
        if q.growth:
            parts.append("so với tháng trước")
        if q.share:
            parts.append("tỷ trọng")
        if q.dims:
            parts.append("theo " + ", ".join(dims[d]["label"].lower() for d in q.dims))
        for d, v in q.filters.items():
            parts.append(f"{dims[d]['label']}: " + ", ".join(dims[d]["values"][x][0] for x in v))
        a, b = q.months or (1, self.last)
        parts.append(f"tháng {a}/{self.year}" if a == b else f"tháng {a}–{b}/{self.year}")
        if q.limit:
            parts.append(f"{q.limit} {'cao' if q.order == 'DESC' else 'thấp'} nhất")
        return " · ".join(parts)

    def ask(self, question: str) -> dict:
        try:
            q = self.parse(question)
        except Declined as e:
            return {"status": "declined", "message": str(e)}
        metrics, dims = self.model["metrics"], self.model["dimensions"]
        return {"status": "ok", "sql": self.compile(q), "understood": self.explain(q),
                "definitions": [f"{metrics[m]['label']}: {metrics[m]['definition']}" for m in q.metrics],
                "formats": {**{metrics[m]["label"]: metrics[m]["format"] for m in q.metrics},
                            "Tỷ trọng": "percent", "So với tháng trước": "growth"},
                "dims": [dims[d]["label"] for d in q.dims],
                "chart": None if not q.dims or q.limit == 1 else "line" if q.dims == ["month"] else "bar"}
