"""Generates data/egypt_retail_sales.csv (synthetic Egypt retail data, 2025-01 to 2026-06).
Run once:  python generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
dates = pd.date_range("2025-01-01", "2026-06-30", freq="D")
branches = {"Cairo": 1.35, "Alexandria": 1.05, "Giza": 0.95, "New Capital": 0.80, "Mansoura": 0.55}
cats = {  # base daily revenue (EGP), base margin
    "Electronics": (9000, 0.19), "Home Appliances": (7000, 0.24), "Groceries": (6500, 0.16),
    "Fashion": (5000, 0.32), "Beauty & Care": (3800, 0.42)}
chans = {"In-Store": 0.55, "Online": 0.33, "Mobile App": 0.12}

rows = []
for d in dates:
    season = 1 + 0.25 * np.sin((d.dayofyear / 365) * 2 * np.pi - 1.2)
    growth = 1 + 0.12 * ((d - dates[0]).days / 365)
    weekend = 1.15 if d.dayofweek in (4, 5) else 1.0
    ramadan = 1.2 if (d.year == 2025 and d.month == 3) or (d.year == 2026 and d.month in (2, 3)) else 1.0
    for b, bm in branches.items():
        for c, (base, margin) in cats.items():
            for ch, share in chans.items():
                rev = base * bm * share * season * growth * weekend * ramadan * rng.lognormal(0, 0.18)
                m = margin + rng.normal(0, 0.015)
                rating = np.clip(rng.normal(4.4, 0.25), 1, 5)
                # Planted story: Giza Electronics problem in Q1 2026
                if b == "Giza" and c == "Electronics" and d >= pd.Timestamp("2026-01-01") and d < pd.Timestamp("2026-04-01"):
                    m -= 0.045
                    rating = np.clip(rng.normal(3.6, 0.3), 1, 5)
                mkt = rev * rng.uniform(0.04, 0.09) * (1.4 if ch != "In-Store" else 0.8)
                rows.append((d, b, c, ch, max(1, int(rev / rng.uniform(380, 520))),
                             round(rev, 2), round(rev * m - mkt * 0.2, 2), round(mkt, 2), round(rating, 2)))

df = pd.DataFrame(rows, columns=["Date", "Branch", "Category", "Channel", "Orders",
                                 "Revenue_EGP", "Profit_EGP", "Marketing_Spend_EGP", "Rating"])
out = Path(__file__).parent / "data" / "egypt_retail_sales.csv"
df.to_csv(out, index=False)
print(f"{len(df):,} rows -> {out} ({out.stat().st_size/1e6:.1f} MB)")
