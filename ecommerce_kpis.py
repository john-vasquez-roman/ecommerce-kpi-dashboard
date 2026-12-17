"""E-commerce KPI dashboard (demo).

Generates a synthetic Shopify-style order dataset (or reads your own CSV) and builds
a self-contained HTML report with the KPIs an e-commerce manager tracks weekly:
revenue, orders, AOV, repeat-customer rate, channel/marketplace mix, top products,
return rate and monthly cohort retention.

Usage:
    python ecommerce_kpis.py                 # synthetic data -> report.html
    python ecommerce_kpis.py --csv orders.csv
CSV columns: order_id, order_date, customer_id, channel, product, units, unit_price, returned (0/1)
"""
from __future__ import annotations

import argparse
import base64
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CHANNELS = {"Online store": 0.55, "Marketplace A": 0.2, "Marketplace B": 0.15, "Wholesale B2B": 0.1}
PRODUCTS = {"Leggings": 45, "Sports bra": 32, "Hoodie": 59, "Shorts": 29, "T-shirt": 24, "Jacket": 89}


def synthetic_orders(n_orders: int = 6000, seed: int = 7) -> pd.DataFrame:
    """Create a realistic-looking order log for 2024 with growth and seasonality."""
    rng = np.random.default_rng(seed)
    days = pd.date_range("2024-01-01", "2024-12-31", freq="D")
    # growth over the year + Black Friday / December peak
    weights = np.linspace(1, 2.2, len(days))
    weights[(days.month == 11) & (days.day >= 20)] *= 3
    weights[days.month == 12] *= 1.8
    weights /= weights.sum()
    dates = rng.choice(days, size=n_orders, p=weights)
    n_customers = int(n_orders * 0.62)
    customers = rng.integers(1, n_customers + 1, size=n_orders)
    channels = rng.choice(list(CHANNELS), size=n_orders, p=list(CHANNELS.values()))
    products = rng.choice(list(PRODUCTS), size=n_orders)
    units = rng.choice([1, 1, 1, 2, 2, 3], size=n_orders)
    price = np.array([PRODUCTS[p] for p in products]) * rng.uniform(0.85, 1.0, size=n_orders)
    price = np.where(channels == "Wholesale B2B", price * 0.55, price)
    units = np.where(channels == "Wholesale B2B", units * 12, units)
    returned = rng.random(n_orders) < np.where(channels == "Online store", 0.08, 0.05)
    return pd.DataFrame({
        "order_id": np.arange(100001, 100001 + n_orders),
        "order_date": pd.to_datetime(dates),
        "customer_id": customers,
        "channel": channels,
        "product": products,
        "units": units,
        "unit_price": price.round(2),
        "returned": returned.astype(int),
    }).sort_values("order_date").reset_index(drop=True)


def compute_kpis(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["revenue"] = df["units"] * df["unit_price"]
    net = df.loc[df["returned"] == 0, "revenue"].sum()
    orders_per_customer = df.groupby("customer_id")["order_id"].nunique()
    return {
        "Gross revenue": df["revenue"].sum(),
        "Net revenue (after returns)": net,
        "Orders": df["order_id"].nunique(),
        "Customers": df["customer_id"].nunique(),
        "Average order value (AOV)": df["revenue"].sum() / df["order_id"].nunique(),
        "Repeat-customer rate": (orders_per_customer > 1).mean(),
        "Return rate (orders)": df["returned"].mean(),
    }


def cohort_retention(df: pd.DataFrame) -> pd.DataFrame:
    d = df[["customer_id", "order_date"]].copy()
    d["order_month"] = d["order_date"].dt.to_period("M")
    d["cohort"] = d.groupby("customer_id")["order_month"].transform("min")
    d["age"] = (d["order_month"] - d["cohort"]).apply(lambda x: x.n)
    table = d.groupby(["cohort", "age"])["customer_id"].nunique().unstack(fill_value=0)
    return (table.div(table[0], axis=0) * 100).round(1).iloc[:, :6]


def fig_to_img(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=110)
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'


def build_report(df: pd.DataFrame, out: Path) -> Path:
    df = df.copy()
    df["revenue"] = df["units"] * df["unit_price"]
    k = compute_kpis(df)

    monthly = df.set_index("order_date").resample("MS")["revenue"].sum()
    fig, ax = plt.subplots(figsize=(8, 3))
    monthly.plot(ax=ax, marker="o", color="#1f3a5f")
    ax.set_title("Monthly gross revenue")
    ax.set_ylabel("EUR")
    img_monthly = fig_to_img(fig)

    mix = df.groupby("channel")["revenue"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(6, 3))
    mix.plot.barh(ax=ax, color="#3b7dd8")
    ax.set_title("Revenue by channel / marketplace")
    img_mix = fig_to_img(fig)

    top = (df.groupby("product").agg(revenue=("revenue", "sum"), units=("units", "sum"),
                                     return_rate=("returned", "mean"))
             .sort_values("revenue", ascending=False))
    top["return_rate"] = (top["return_rate"] * 100).round(1).astype(str) + " %"
    top["revenue"] = top["revenue"].round(0)

    fmt = {k_: (f"{v:,.0f} €" if "revenue" in k_.lower() or "value" in k_.lower()
                else f"{v:.1%}" if "rate" in k_.lower() else f"{v:,.0f}") for k_, v in k.items()}
    cards = "".join(f'<div class="card"><div class="v">{v}</div><div class="l">{k_}</div></div>'
                    for k_, v in fmt.items())
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>E-commerce KPI report</title>
<style>body{{font-family:Arial,sans-serif;margin:30px;color:#222}}h1{{color:#1f3a5f}}
.cards{{display:flex;flex-wrap:wrap;gap:12px}}.card{{background:#f2f5fa;border-radius:8px;padding:14px 18px;min-width:170px}}
.v{{font-size:22px;font-weight:bold;color:#1f3a5f}}.l{{font-size:12px;color:#555}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ddd;padding:4px 8px;text-align:right}}</style></head><body>
<h1>E-commerce KPI report</h1><p>Period: {df['order_date'].min():%Y-%m-%d} → {df['order_date'].max():%Y-%m-%d} · Demo data</p>
<div class="cards">{cards}</div><h2>Trend</h2>{img_monthly}<h2>Channel mix</h2>{img_mix}
<h2>Products</h2>{top.to_html()}<h2>Monthly cohort retention (% of customers returning)</h2>{cohort_retention(df).to_html()}
</body></html>"""
    out.write_text(html, encoding="utf-8")
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", help="Orders CSV (optional)")
    p.add_argument("--out", default="report.html")
    a = p.parse_args()
    df = pd.read_csv(a.csv, parse_dates=["order_date"]) if a.csv else synthetic_orders()
    if not a.csv:
        df.to_csv("sample_orders.csv", index=False)
    path = build_report(df, Path(a.out))
    for k_, v in compute_kpis(df).items():
        print(f"{k_:32s} {v:,.3f}")
    print(f"Report written to {path}")


if __name__ == "__main__":
    main()
