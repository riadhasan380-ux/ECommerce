-- Inventory health and returns.

-- Stockout rate per store: share of store-product-days with closing stock of zero or less.
create or replace table store_stockouts as
select
    i.StoreID,
    st.StoreName,
    count(*) as product_days,
    sum(case when i.ClosingStock <= 0 then 1 else 0 end) as stockout_days,
    round(100.0 * sum(case when i.ClosingStock <= 0 then 1 else 0 end) / count(*), 2) as stockout_pct
from inventory i
join stores st on st.StoreID = i.StoreID
group by i.StoreID, st.StoreName
order by stockout_pct desc;

-- Reorder alerts: products whose latest closing stock is below their reorder level.
create or replace table reorder_alerts as
with latest as (
    select
        i.StoreID,
        i.ProductID,
        i.InventoryDate,
        i.ClosingStock,
        row_number() over (partition by i.StoreID, i.ProductID order by i.InventoryDate desc) as rn
    from inventory i
)
select
    l.StoreID,
    l.ProductID,
    p.ProductName,
    l.InventoryDate,
    l.ClosingStock,
    p.ReorderLevel,
    l.ClosingStock - p.ReorderLevel as gap_to_reorder
from latest l
join products p on p.ProductID = l.ProductID
where l.rn = 1
  and l.ClosingStock < p.ReorderLevel
order by gap_to_reorder;

-- Return rate by category: returned units / sold units.
-- Only returns that match a valid sales line (same order and product) are counted, so the
-- numerator and denominator cover the same sales. Unmatched returns are reported separately
-- in returns_data_check.
create or replace table return_rate_by_category as
with returned as (
    select
        p.CategoryID,
        sum(r.ReturnQty) as returned_units,
        sum(r.RefundAmount) as refund_amount
    from returns r
    join products p on p.ProductID = r.ProductID
    where exists (
        select 1 from sales_lines s
        where s.OrderID = r.OrderID and s.ProductID = r.ProductID
    )
    group by p.CategoryID
),
sold as (
    select CategoryID, sum(Quantity) as sold_units
    from sales_lines
    group by CategoryID
)
select
    c.CategoryName,
    sd.sold_units,
    coalesce(rt.returned_units, 0) as returned_units,
    round(100.0 * coalesce(rt.returned_units, 0) / sd.sold_units, 2) as return_rate_pct,
    round(coalesce(rt.refund_amount, 0), 2) as refund_amount
from sold sd
join categories c on c.CategoryID = sd.CategoryID
left join returned rt on rt.CategoryID = sd.CategoryID
order by return_rate_pct desc;

-- Return reasons for matched returns, with each reason's share of those returns.
create or replace table return_reasons as
select
    r.ReturnReason,
    count(*) as return_count,
    round(100.0 * count(*) / sum(count(*)) over (), 2) as pct_of_returns,
    round(sum(r.RefundAmount), 2) as refund_amount
from returns r
where exists (
    select 1 from sales_lines s
    where s.OrderID = r.OrderID and s.ProductID = r.ProductID
)
group by r.ReturnReason
order by return_count desc;

-- Data check: how many returns match a valid sales line (same order and product).
create or replace table returns_data_check as
select
    count(*) as returns_total,
    sum(case when exists (
        select 1 from sales_lines s
        where s.OrderID = r.OrderID and s.ProductID = r.ProductID
    ) then 1 else 0 end) as returns_matching_valid_sale_line
from returns r;
