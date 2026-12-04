-- Profitability by category, store and product, and monthly revenue.
-- Gross profit = net revenue - cost. Gross margin % = gross profit / net revenue x 100.
create or replace table category_profitability as
select
    c.CategoryName,
    sum(s.Quantity) as units,
    round(sum(s.net_revenue), 2) as net_revenue,
    round(sum(s.cost), 2) as cost,
    round(sum(s.net_revenue) - sum(s.cost), 2) as gross_profit,
    round(100.0 * (sum(s.net_revenue) - sum(s.cost)) / sum(s.net_revenue), 2) as gross_margin_pct
from sales_lines s
join categories c on c.CategoryID = s.CategoryID
group by c.CategoryName
order by gross_profit desc;

create or replace table store_profitability as
select
    st.StoreID,
    st.StoreName,
    st.Region,
    round(sum(s.net_revenue), 2) as net_revenue,
    round(sum(s.net_revenue) - sum(s.cost), 2) as gross_profit,
    round(100.0 * (sum(s.net_revenue) - sum(s.cost)) / sum(s.net_revenue), 2) as gross_margin_pct
from sales_lines s
join stores st on st.StoreID = s.StoreID
group by st.StoreID, st.StoreName, st.Region
order by gross_profit desc;

create or replace table product_profitability as
select
    p.ProductID,
    p.ProductName,
    c.CategoryName,
    sum(s.Quantity) as units,
    round(sum(s.net_revenue), 2) as net_revenue,
    round(sum(s.net_revenue) - sum(s.cost), 2) as gross_profit,
    round(100.0 * (sum(s.net_revenue) - sum(s.cost)) / sum(s.net_revenue), 2) as gross_margin_pct
from sales_lines s
join products p on p.ProductID = s.ProductID
join categories c on c.CategoryID = p.CategoryID
group by p.ProductID, p.ProductName, c.CategoryName
order by gross_profit desc;

create or replace table monthly_revenue as
select
    order_month,
    round(sum(net_revenue), 2) as net_revenue,
    count(distinct OrderID) as orders,
    sum(Quantity) as units
from sales_lines
group by order_month
order by order_month;
