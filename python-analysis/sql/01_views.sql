-- Core sales view used by every later module.
-- Sales = order lines on orders that are Completed or Shipped and whose payment is Paid.
-- Net revenue = quantity x unit price x (1 - discount). Discounts are whole percentages (0-20).
-- Cost uses the current UnitCost from Products (the dataset has no historical cost).
create or replace view sales_lines as
select
    d.OrderDetailID,
    o.OrderID,
    o.CustomerID,
    o.StoreID,
    cast(o.OrderDate as date) as order_date,
    date_trunc('month', o.OrderDate) as order_month,
    d.ProductID,
    p.CategoryID,
    d.Quantity,
    d.UnitPrice,
    d.DiscountPct,
    d.Quantity * d.UnitPrice * (1 - d.DiscountPct / 100.0) as net_revenue,
    d.Quantity * p.UnitCost as cost
from orderdetails d
join orders o on o.OrderID = d.OrderID
join products p on p.ProductID = d.ProductID
where o.OrderStatus in ('Completed', 'Shipped')
  and o.PaymentStatus = 'Paid';
