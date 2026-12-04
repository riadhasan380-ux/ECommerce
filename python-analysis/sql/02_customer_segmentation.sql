-- RFM segmentation: recency, frequency and monetary value per customer.
-- Each dimension is split into 5 buckets with NTILE(5). A score of 5 is best.
-- Recency is measured against the latest order date in the data.
create or replace table customer_rfm as
with customer_totals as (
    select
        CustomerID,
        max(order_date) as last_order_date,
        count(distinct OrderID) as frequency,
        sum(net_revenue) as monetary
    from sales_lines
    group by CustomerID
),
as_of as (
    select max(order_date) as as_of_date from sales_lines
),
scored as (
    select
        c.CustomerID,
        date_diff('day', c.last_order_date, a.as_of_date) as recency_days,
        c.frequency,
        round(c.monetary, 2) as monetary,
        -- Largest recency (longest gap) goes in bucket 1, so the most recent buyers get 5.
        -- Many customers tie on frequency and recency, so CustomerID breaks the ties.
        -- Without it the bucket a tied customer lands in can change between runs.
        ntile(5) over (order by date_diff('day', c.last_order_date, a.as_of_date) desc, c.CustomerID) as r_score,
        ntile(5) over (order by c.frequency, c.CustomerID) as f_score,
        ntile(5) over (order by c.monetary, c.CustomerID) as m_score
    from customer_totals c
    cross join as_of a
)
select
    *,
    case
        when r_score >= 4 and f_score >= 4 then 'Champions'
        when f_score >= 4 and r_score >= 3 then 'Loyal'
        when r_score >= 4 then 'Recent, low frequency'
        when r_score <= 2 and f_score >= 3 then 'At risk'
        when r_score <= 2 and f_score <= 2 then 'Lost'
        else 'Other'
    end as segment
from scored;

create or replace table rfm_segment_summary as
select
    segment,
    count(*) as customers,
    round(100.0 * count(*) / sum(count(*)) over (), 2) as pct_of_customers,
    round(avg(monetary), 2) as avg_monetary,
    round(avg(frequency), 2) as avg_orders
from customer_rfm
group by segment
order by customers desc;
