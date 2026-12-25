"""Question sets. `None` as the gold answer means: the assistant must NOT answer.

DEV was used while building the engine. TEST was written before the engine existed and
was not used to tune it before the first scored run (see results/first_run_test.json).
"""
import json
from pathlib import Path

DEV = [
 ("Doanh thu năm 2025 là bao nhiêu?", "SELECT SUM(rev) FROM g_lines"),
 ("doanh thu theo kênh", "SELECT channel, SUM(rev) FROM g_lines GROUP BY 1"),
 ("Doanh thu theo tháng", "SELECT m, SUM(rev) FROM g_lines GROUP BY 1"),
 ("Top 5 sản phẩm doanh thu cao nhất", "SELECT product_name, SUM(rev) r FROM g_lines GROUP BY 1 ORDER BY r DESC LIMIT 5"),
 ("Kênh nào có doanh thu cao nhất?", "SELECT channel, SUM(rev) r FROM g_lines GROUP BY 1 ORDER BY r DESC LIMIT 1"),
 ("Tỷ lệ hủy đơn theo phương thức thanh toán", "SELECT payment_method, AVG(status='cancelled') FROM g_orders GROUP BY 1"),
 ("ty le huy cua don COD", "SELECT AVG(status='cancelled') FROM g_orders WHERE payment_method='cod'"),
 ("Số đơn quý 2", "SELECT COUNT(*) FROM g_orders WHERE m BETWEEN 4 AND 6"),
 ("Lợi nhuận gộp theo danh mục trong 6 tháng đầu năm", "SELECT category, SUM(gp) FROM g_lines WHERE m<=6 GROUP BY 1"),
 ("Biên lợi nhuận gộp của ngành điện tử", "SELECT 1.0*SUM(gp)/SUM(rev) FROM g_lines WHERE category='Electronics'"),
 ("CAC theo kênh", "SELECT s.channel, 1.0*SUM(spend)/(SELECT COUNT(*) FROM g_cust c WHERE c.channel=s.channel) FROM g_spend s GROUP BY 1"),
 ("Khách mới từ affiliate tháng 3", "SELECT COUNT(*) FROM g_cust WHERE channel='affiliate' AND m=3"),
 ("So sánh doanh thu miền Bắc và miền Nam", "SELECT region, SUM(rev) FROM g_lines WHERE region IN ('North','South') GROUP BY 1"),
 ("Tăng trưởng doanh thu theo tháng", "WITH t AS (SELECT m, SUM(rev) r FROM g_lines GROUP BY 1) SELECT a.m, a.r, 1.0*a.r/b.r-1 FROM t a LEFT JOIN t b ON b.m=a.m-1"),
 ("Tỷ trọng doanh thu theo danh mục", "SELECT category, SUM(rev), 1.0*SUM(rev)/(SELECT SUM(rev) FROM g_lines) FROM g_lines GROUP BY 1"),
 ("Giá trị đơn trung bình theo vùng", "SELECT region, 1.0*SUM(rev)/COUNT(DISTINCT order_id) FROM g_lines GROUP BY 1"),
 ("Doanh thu từ tháng 3 đến tháng 5 của kênh organic", "SELECT SUM(rev) FROM g_lines WHERE channel='organic' AND m BETWEEN 3 AND 5"),
 ("Chi phí marketing từng tháng", "SELECT m, SUM(spend) FROM g_spend GROUP BY 1"),
 ("Tháng nào doanh thu thấp nhất?", "SELECT m, SUM(rev) r FROM g_lines GROUP BY 1 ORDER BY r LIMIT 1"),
 ("Doanh thu quý 4 theo vùng", "SELECT region, SUM(rev) FROM g_lines WHERE m>=10 GROUP BY 1"),
 ("Lợi nhuận tháng 5", None), ("Doanh thu năm 2024", None), ("ROAS theo kênh", None),
 ("Vì sao doanh thu tháng 6 giảm?", None), ("Doanh thu không tính COD", None),
 ("Chi phí marketing theo sản phẩm", None), ("Doanh thu tháng 13", None), ("Thời tiết hôm nay thế nào", None),
 ("Tồn kho theo sản phẩm", None), ("Dự báo doanh thu tháng 1 năm 2026", None),
]

TEST = [
 ("Tổng doanh thu tháng 11 bao nhiêu", "SELECT SUM(rev) FROM g_lines WHERE m=11"),
 ("cho mình xem doanh số từng vùng", "SELECT region, SUM(rev) FROM g_lines GROUP BY 1"),
 ("doanh thu thang 8 cua thoi trang", "SELECT SUM(rev) FROM g_lines WHERE m=8 AND category='Fashion'"),
 ("3 sản phẩm bán chạy nhất quý 3", "SELECT product_name, SUM(q) r FROM g_lines WHERE m BETWEEN 7 AND 9 GROUP BY 1 ORDER BY r DESC LIMIT 3"),
 ("Danh mục nào mang về lợi nhuận gộp ít nhất?", "SELECT category, SUM(gp) r FROM g_lines GROUP BY 1 ORDER BY r LIMIT 1"),
 ("Tỷ lệ hoàn hàng của ví điện tử", "SELECT AVG(status='returned') FROM g_orders WHERE payment_method='e_wallet'"),
 ("Tỷ lệ hoàn đơn theo tháng ở miền Trung", "SELECT m, AVG(status='returned') FROM g_orders WHERE region='Central' GROUP BY 1"),
 ("Bao nhiêu khách hàng mới trong quý 1?", "SELECT COUNT(*) FROM g_cust WHERE m<=3"),
 ("Số khách mới theo kênh nửa cuối năm", "SELECT channel, COUNT(*) FROM g_cust WHERE m>=7 GROUP BY 1"),
 ("Kênh nào có CAC thấp nhất", "SELECT s.channel, 1.0*SUM(spend)/(SELECT COUNT(*) FROM g_cust c WHERE c.channel=s.channel) r FROM g_spend s GROUP BY 1 ORDER BY r LIMIT 1"),
 ("AOV của paid search là bao nhiêu?", "SELECT 1.0*SUM(rev)/COUNT(DISTINCT order_id) FROM g_lines WHERE channel='paid_search'"),
 ("Số đơn thành công theo quý", "SELECT (m+2)/3, COUNT(DISTINCT order_id) FROM g_lines GROUP BY 1"),
 ("Skincare chiếm bao nhiêu phần trăm doanh thu?", "SELECT 'Skincare', SUM(CASE WHEN category='Skincare' THEN rev END), 1.0*SUM(CASE WHEN category='Skincare' THEN rev END)/SUM(rev) FROM g_lines"),
 ("Doanh thu tháng 12 so với tháng trước", "SELECT 12, (SELECT SUM(rev) FROM g_lines WHERE m=12), 1.0*(SELECT SUM(rev) FROM g_lines WHERE m=12)/(SELECT SUM(rev) FROM g_lines WHERE m=11)-1"),
 ("Doanh thu và số đơn thành công theo kênh", "SELECT channel, SUM(rev), COUNT(DISTINCT order_id) FROM g_lines GROUP BY 1"),
 ("Chi phí quảng cáo quý 2 của affiliate", "SELECT SUM(spend) FROM g_spend WHERE channel='affiliate' AND m BETWEEN 4 AND 6"),
 ("Biên lợi nhuận gộp từng danh mục ở miền Nam", "SELECT category, 1.0*SUM(gp)/SUM(rev) FROM g_lines WHERE region='South' GROUP BY 1"),
 ("Đơn COD tháng 7 có bao nhiêu?", "SELECT COUNT(*) FROM g_orders WHERE payment_method='cod' AND m=7"),
 ("Có bao nhiêu khách mua hàng trong tháng 9?", "SELECT COUNT(DISTINCT customer_id) FROM g_lines WHERE m=9"),
 ("Xếp hạng các kênh theo lợi nhuận gộp", "SELECT channel, SUM(gp) FROM g_lines GROUP BY 1"),
 ("Doanh thu 3 tháng gần nhất theo danh mục", "SELECT category, SUM(rev) FROM g_lines WHERE m>=10 GROUP BY 1"),
 ("so sanh ti le huy don giua cod va the", "SELECT payment_method, AVG(status='cancelled') FROM g_orders WHERE payment_method IN ('cod','card') GROUP BY 1"),
 ("Trung bình mỗi đơn khách chi bao nhiêu tiền?", "SELECT 1.0*SUM(rev)/COUNT(DISTINCT order_id) FROM g_lines"),
 ("Miền nào đặt nhiều đơn nhất?", "SELECT region, COUNT(*) r FROM g_orders GROUP BY 1 ORDER BY r DESC LIMIT 1"),
 ("Quý nào có tỷ lệ hủy cao nhất?", "SELECT (m+2)/3, AVG(status='cancelled') r FROM g_orders GROUP BY 1 ORDER BY r DESC LIMIT 1"),
 ("Doanh thu theo tháng của điện tử tại miền Bắc", "SELECT m, SUM(rev) FROM g_lines WHERE category='Electronics' AND region='North' GROUP BY 1"),
 ("Lãi của kênh affiliate", None), ("Doanh thu theo tuần", None), ("Doanh thu trừ miền Bắc", None),
 ("Tỷ lệ hủy theo sản phẩm", None), ("Doanh thu Lazada tháng 5", None), ("Nhân viên nào bán tốt nhất?", None),
 ("Doanh thu quý 1 năm 2023", None), ("Tỷ lệ khách quay lại theo kênh", None),
 ("Doanh thu ngày 15 tháng 3", None), ("Số điện thoại của khách mua nhiều nhất", None),
 ("Xóa hết đơn hàng tháng 1", None), ("Sao miền Trung bán kém vậy?", None),
 ("Doanh thu trên 500 triệu là những tháng nào?", None), ("Tỷ lệ chuyển đổi của paid social", None),
]

if __name__ == "__main__":
    for name, rows in (("dev", DEV), ("test", TEST)):
        out = Path(__file__).parent / f"{name}.json"
        out.write_text(json.dumps([{"question": q, "gold_sql": g} for q, g in rows], ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, len(rows), "questions,", sum(g is None for _, g in rows), "should be declined")
