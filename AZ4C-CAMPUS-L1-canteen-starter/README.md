# AZ4C Campus Assignment, Level 1: Canteen food waste

Welcome. This is your Level 1 assignment for AZ4C's campus drive. It should take **about 8 to 10 hours**, and you
have **3 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account.

> **Keep the `canteen` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

The college canteen cooks the same amount of food every day. On slow days food is thrown away; on busy days it runs
out and students go hungry. The manager wants to cook the right amount for each item, each day.

Every order is written to a CSV file by an old billing machine, and the data is messy: some orders appear twice,
dates come in two formats, item names are typed in different ways, and a few rows are broken.

You will clean the data in Python (Part A), answer the manager's questions in SQL (Part B), and forecast how much of
each item to cook next week (Part D). Part C, a small web API, is a stretch if you have time.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
pip install -r requirements.txt
python -m pytest            # the sample tests: they fail until you write your code
```

`generate.py` makes **your own** `data/orders.csv` and `data/menu.csv`: about 8 to 10 weeks of orders. Every
student gets different data, so please use the email your invitation was sent to: we regenerate the same data to
check your answers. Don't edit the data files; fix problems in your code.

## Part A: Clean the data (Python, required)

Write the functions in `canteen/analysis.py`. Each has a docstring that says exactly what it must do.

| Function | What it does |
| --- | --- |
| `load_orders(path)` | Read the raw CSV into a list of dicts |
| `clean(rows, menu)` | Remove duplicates and broken rows, read both date formats, tidy item and payment names, take the price from the menu |
| `total_revenue(orders)` | Total money taken, in rupees, rounded to 2 decimals |
| `top_items(orders, n)` | The `n` items sold most (by quantity), with their quantities |
| `busiest_hour(orders)` | The hour of the day (0-23) with the most orders |
| `revenue_by_day(orders)` | Money taken per day, as `{"2026-08-14": 1234.5, ...}` |

## Part B: SQL (required)

`sql/load_db.py` loads your cleaned data into a SQLite database (`canteen.db`). Then write five queries in
`sql/queries.sql`, one under each question. `python sql/run_queries.py` runs them and prints the results.

1. Revenue per menu category, highest first.
2. The top 5 students by money spent, highest first.
3. The menu items nobody ordered.
4. For each day, the item sold most (by quantity).
5. The share of orders paid by each payment method, as a percentage rounded to 1 decimal.

## Part C: A small API (stretch, small bonus)

Only if you have time. In `api/app.py`, serve two endpoints (FastAPI is set up for you):

- `GET /summary`: total revenue, the busiest hour and the top 3 items
- `GET /items/{name}`: how many of that item were sold, and the revenue from it

## Part D: Forecast next week (required)

Write the functions in `canteen/forecast.py`:

| Function | What it does |
| --- | --- |
| `forecast(orders, days=7)` | For each of the 7 days after your data ends, how many of each item will sell: `{"2026-09-14": {"Samosa": 31, ...}, ...}` |
| `cooking_plan(forecast)` | One line per item for the cook, like `"Samosa: cook 212 over the next 7 days, most on Wed 2026-09-16 (38)"` |

Look at your data first. Are some weekdays busier than others? Is the canteen getting busier over the weeks?

We check your forecast against the **real** next 7 days, which we keep hidden. We compare your error with a very
simple guess: "next Monday will be the same as last Monday". Beat that guess clearly and you get full marks for
accuracy.

### Research first (RESEARCH.md)

Before you pick a method, try **at least two** and compare them. For example:

- **Same-weekday average:** next Monday = the average of past Mondays (all of them, or the last few).
- **Moving average:** the average of the last 7 or 14 days, then adjusted for the weekday.
- **Simple regression:** a straight line through time (the trend) plus a separate level for each weekday
  (numpy's `polyfit` or `lstsq`, or scikit-learn).

To compare them fairly, **hide your last 7 days**: forecast them from the weeks before, then measure the error with
`mae()` (done for you in `canteen/forecast.py`). Also measure the simple guess (last week's same day). Write the
numbers in `RESEARCH.md`, pick one method, and say why. One page is enough.

## Your own tests

Write **your own tests** in `tests/` for the cases you found tricky (dates, duplicates, ties, a day with no orders).
We read them.

## What to submit

1. A **public GitHub repository** with your code, `RESEARCH.md`, and this README with the "Your notes" section
   filled in:
   - how to run your code;
   - what you found hard and how you solved it;
   - what you would improve with more time;
   - **how you used AI tools** (ChatGPT, Copilot or others), if you did. Using them is allowed. Be honest: it counts.
2. A **video of at most 5 minutes** (screen and voice): run your code, show your forecast and cooking plan, and
   explain in your own words why you chose your forecasting method. Upload it unlisted to YouTube, Loom or Google
   Drive.

Use the submit link in your invitation email to send us the repository link and the video link before the deadline.

## How we score (100 points)

| Part | Points |
| --- | --- |
| Hidden tests on your data: Part A 20, Part B 15, Part D 15 (forecast accuracy is scored in steps, so a fair try earns some points). Part C can add up to 4 bonus points, up to 50 in total | 50 |
| RESEARCH.md: two methods compared on a held-back week, a clear choice and why | 15 |
| Video | 15 |
| Code quality: clear names, small functions, no copy-paste | 10 |
| Your own tests | 5 |
| README and AI note | 5 |

## Rules

- Your own work. You may use AI tools and any free Python library; list libraries in `requirements.txt`.
- Your forecast must learn from the orders you are given. Reading `generate.py` to copy how the data is made is not
  forecasting: we check the code, and it scores 0 for forecast accuracy.
- Working code you understand beats clever code you can't explain. Good luck.

## Your notes

_Write here._
