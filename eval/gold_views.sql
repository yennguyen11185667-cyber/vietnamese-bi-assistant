-- Helper views for the hand-written gold answers. The assistant never sees these.
CREATE TEMP VIEW g_lines AS
SELECT o.order_id, o.customer_id, CAST(substr(o.order_date,6,2) AS INT) AS m, o.payment_method, c.channel, c.region,
       p.category, p.product_name, i.quantity AS q, i.quantity*i.unit_price AS rev,
       i.quantity*(i.unit_price-p.unit_cost) AS gp
FROM orders o JOIN order_items i ON i.order_id=o.order_id JOIN products p ON p.product_id=i.product_id
JOIN customers c ON c.customer_id=o.customer_id WHERE o.status='completed';
CREATE TEMP VIEW g_orders AS
SELECT o.*, CAST(substr(o.order_date,6,2) AS INT) AS m, c.channel, c.region
FROM orders o JOIN customers c ON c.customer_id=o.customer_id;
CREATE TEMP VIEW g_cust AS SELECT *, CAST(substr(signup_date,6,2) AS INT) AS m FROM customers;
CREATE TEMP VIEW g_spend AS SELECT *, CAST(substr(month,6,2) AS INT) AS m FROM marketing_spend;
