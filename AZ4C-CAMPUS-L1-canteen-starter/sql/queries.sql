-- Part B: write one query under each question. Tables: menu(item, category, price) and
-- orders(order_id, ts, day, hour, student_id, item, qty, payment). Money = qty * the menu's price.

-- Q1 Revenue per menu category, highest first. Columns: category, revenue (rounded to 2 decimals).


-- Q2 The top 5 students by money spent, highest first (a tie: by student_id). Columns: student_id, spent (2 decimals).


-- Q3 The menu items nobody ordered, in alphabetical order. Column: item.


-- Q4 For each day, the item sold most by quantity (a tie: the item first alphabetically), in date order.
--    Columns: day, item, qty.


-- Q5 The share of orders paid by each payment method, as a percentage rounded to 1 decimal, highest first
--    (a tie: by payment). Columns: payment, pct.
