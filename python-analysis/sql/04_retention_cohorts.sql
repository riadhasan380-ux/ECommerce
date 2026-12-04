-- Monthly retention cohorts.
-- A customer's cohort is the month of their first sale. month_index 0 is that month.
-- retention_pct = customers who bought in month_index / cohort size x 100.
create or replace table customer_first_order as
select
    CustomerID,
    min(order_month) as cohort_month
from sales_lines
group by CustomerID;

create or replace table cohort_retention as
with activity as (
    select
        s.CustomerID,
        f.cohort_month,
        s.order_month,
        date_diff('month', f.cohort_month, s.order_month) as month_index
    from sales_lines s
    join customer_first_order f on f.CustomerID = s.CustomerID
),
sizes as (
    select cohort_month, count(*) as cohort_size
    from customer_first_order
    group by cohort_month
)
select
    a.cohort_month,
    a.month_index,
    count(distinct a.CustomerID) as active_customers,
    z.cohort_size,
    round(100.0 * count(distinct a.CustomerID) / z.cohort_size, 2) as retention_pct
from activity a
join sizes z on z.cohort_month = a.cohort_month
group by a.cohort_month, a.month_index, z.cohort_size
order by a.cohort_month, a.month_index;
