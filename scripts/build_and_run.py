"""Build the Northwind Goods E-Commerce SQLite DB, run SQL queries, and generate SVG visuals."""

from __future__ import annotations

import csv
import datetime as dt
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CSV_DIR = DATA_DIR / "csv"
DB_PATH = DATA_DIR / "ecommerce.db"
QUERIES_DIR = ROOT / "queries"
RESULTS_DIR = ROOT / "results"
VISUALS_DIR = ROOT / "visuals"


def ensure_dirs() -> None:
    for d in (DATA_DIR, CSV_DIR, RESULTS_DIR, VISUALS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def generate_data():
    rng = random.Random(2025)

    products = [
        (1, "Merino Wool Crewneck", "Apparel", 98.00, 38.00),
        (2, "Stretch Chino Pants", "Apparel", 78.00, 29.00),
        (3, "Waterproof Rain Shell", "Apparel", 145.00, 58.00),
        (4, "Organic Cotton Hoodie", "Apparel", 84.00, 31.00),
        (5, "Noise-Canceling Earbuds", "Electronics", 129.00, 56.00),
        (6, "Portable USB-C Power Bank", "Electronics", 54.00, 21.00),
        (7, "Smart Desk Lamp", "Electronics", 72.00, 28.00),
        (8, "Mechanical Mini Keyboard", "Electronics", 115.00, 49.00),
        (9, "Ceramic Pour-Over Set", "Home Goods", 64.00, 22.00),
        (10, "Linen Throw Blanket", "Home Goods", 88.00, 32.00),
        (11, "Cast Iron Skillet 10in", "Home Goods", 68.00, 25.00),
        (12, "Bamboo Organizer Tray", "Home Goods", 39.00, 13.00),
        (13, "Insulated Travel Bottle", "Accessories", 36.00, 12.00),
        (14, "Canvas Commuter Backpack", "Accessories", 92.00, 34.00),
        (15, "Leather Card Wallet", "Accessories", 48.00, 16.00),
    ]
    prod_map = {p[0]: p for p in products}

    regions = ["West", "Northeast", "Midwest", "South"]
    region_weights = [31, 27, 19, 23]
    channels = ["Organic Search", "Email", "Paid Search", "Paid Social", "Referral"]
    channel_weights = [28, 18, 22, 20, 12]

    start_date = dt.date(2025, 1, 1)
    end_date = dt.date(2025, 12, 31)

    customers = []
    orders = []
    order_items = []
    returns = []

    order_id = 1
    oi_id = 1
    ret_id = 1

    # Customer personas to create realistic RFM distribution
    # 18% VIP/Champions (4-7 orders), 32% Repeat (2-3 orders), 50% One-time (1 order)
    for cid in range(1, 1801):
        signup_offset = rng.randint(0, 320)
        signup = start_date + dt.timedelta(days=signup_offset)
        region = rng.choices(regions, weights=region_weights, k=1)[0]
        channel = rng.choices(channels, weights=channel_weights, k=1)[0]
        customers.append((cid, signup.isoformat(), region, channel))

        r = rng.random()
        if r < 0.18:
            n_orders = rng.randint(4, 7)
            vip = True
        elif r < 0.52:
            n_orders = rng.randint(2, 3)
            vip = False
        else:
            n_orders = 1
            vip = False

        span = max(1, (end_date - signup).days)
        order_dates = []
        for idx in range(n_orders):
            if idx == 0:
                od = signup + dt.timedelta(days=rng.randint(0, min(14, span)))
            else:
                prev = order_dates[-1]
                rem = (end_date - prev).days
                if rem <= 18:
                    break
                step = rng.randint(18, min(95, rem))
                od = prev + dt.timedelta(days=step)
            order_dates.append(od)

        for od in order_dates:
            # Q4 holiday bump: slightly higher chance of multi-item & discount
            is_q4 = od.month in (11, 12)
            status = "cancelled" if rng.random() < 0.035 else "completed"
            discount = round(rng.choice([0.0, 0.0, 0.0, 10.0, 15.0, 20.0]) * (1.2 if is_q4 else 1.0), 2)
            shipping = 0.0 if (vip or is_q4 or rng.random() < 0.55) else 7.95
            orders.append((order_id, cid, od.isoformat(), discount, shipping, status))

            n_items = rng.choices([1, 2, 3], weights=[58, 30, 12] if not is_q4 else [45, 37, 18], k=1)[0]
            chosen_prods = rng.sample(products, k=n_items)
            for prod in chosen_prods:
                qty = 2 if rng.random() < (0.18 if vip else 0.09) else 1
                order_items.append((oi_id, order_id, prod[0], qty, prod[3]))

                if status == "completed":
                    cat = prod[2]
                    ret_prob = {"Apparel": 0.20, "Electronics": 0.08, "Accessories": 0.06, "Home Goods": 0.045}[cat]
                    if rng.random() < ret_prob:
                        r_date = min(end_date, od + dt.timedelta(days=rng.randint(5, 25)))
                        if cat == "Apparel":
                            reason = rng.choices(["Wrong Size", "Changed Mind", "Not as Described", "Defective"], weights=[62, 20, 12, 6], k=1)[0]
                        elif cat == "Electronics":
                            reason = rng.choices(["Defective", "Not as Described", "Changed Mind"], weights=[52, 26, 22], k=1)[0]
                        else:
                            reason = rng.choices(["Damaged in Shipping", "Changed Mind", "Not as Described"], weights=[45, 35, 20], k=1)[0]
                        refund = round(prod[3] * qty, 2)
                        returns.append((ret_id, oi_id, r_date.isoformat(), reason, refund))
                        ret_id += 1
                oi_id += 1
            order_id += 1

    return customers, products, orders, order_items, returns


def write_csv(path: Path, headers: list[str], rows: list[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def build_database(customers, products, orders, order_items, returns) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?)", customers)
    conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?)", products)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", orders)
    conn.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?, ?)", order_items)
    conn.executemany("INSERT INTO returns VALUES (?, ?, ?, ?, ?)", returns)
    conn.commit()
    conn.close()

    write_csv(CSV_DIR / "customers.csv", ["customer_id", "signup_date", "region", "acquisition_channel"], customers)
    write_csv(CSV_DIR / "products.csv", ["product_id", "product_name", "category", "unit_price", "unit_cost"], products)
    write_csv(CSV_DIR / "orders.csv", ["order_id", "customer_id", "order_date", "discount_amount", "shipping_cost", "order_status"], orders)
    write_csv(CSV_DIR / "order_items.csv", ["order_item_id", "order_id", "product_id", "quantity", "unit_price"], order_items)
    write_csv(CSV_DIR / "returns.csv", ["return_id", "order_item_id", "return_date", "return_reason", "refund_amount"], returns)


def split_sql_statements(sql_text: str) -> list[str]:
    statements, buf = [], []
    for line in sql_text.splitlines():
        s = line.strip()
        if not s or s.startswith("--"):
            continue
        buf.append(line)
        if s.endswith(";"):
            statements.append("\n".join(buf))
            buf = []
    if buf:
        statements.append("\n".join(buf))
    return statements


def run_all_queries():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    outputs = {}
    for sql_file in sorted(QUERIES_DIR.glob("*.sql")):
        for idx, stmt in enumerate(split_sql_statements(sql_file.read_text(encoding="utf-8")), start=1):
            cur.execute(stmt)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            key = f"{sql_file.stem}_q{idx}"
            outputs[key] = (cols, rows)
            write_csv(RESULTS_DIR / f"{key}.csv", cols, rows)
    conn.close()
    return outputs


def make_bar_svg(title: str, subtitle: str, labels: list[str], values: list[float], fmt: str, color: str, out_path: Path) -> None:
    width, height = 820, 390
    pad_l, pad_r, pad_t, pad_b = 155, 90, 74, 42
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    max_val = max(values) * 1.15

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#0f172a" rx="12"/>',
        f'<text x="36" y="34" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="700">{title}</text>',
        f'<text x="36" y="54" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="12">{subtitle}</text>',
    ]
    step = plot_h / len(labels)
    bar_h = min(34, step * 0.6)
    for i, (lbl, val) in enumerate(zip(labels, values)):
        y = pad_t + i * step + (step - bar_h) / 2
        w = plot_w * val / max_val
        val_txt = f"${val/1000:.1f}k" if fmt == "$k" else f"{val:.1f}%"
        lines.append(f'<text x="{pad_l - 12}" y="{y + bar_h/2 + 4:.1f}" text-anchor="end" fill="#e2e8f0" font-family="Segoe UI, Arial, sans-serif" font-size="12">{lbl}</text>')
        lines.append(f'<rect x="{pad_l}" y="{y:.1f}" width="{w:.1f}" height="{bar_h:.1f}" rx="5" fill="{color}"/>')
        lines.append(f'<text x="{pad_l + w + 8:.1f}" y="{y + bar_h/2 + 4:.1f}" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600">{val_txt}</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ensure_dirs()
    data = generate_data()
    build_database(*data)
    outputs = run_all_queries()

    _, rfm_rows = outputs["04_rfm_segmentation_q1"]
    make_bar_svg(
        "Net Revenue by RFM Customer Segment (2025)",
        "Northwind Goods — NTILE(4) Recency, Frequency & Monetary Segmentation",
        [r[0] for r in rfm_rows],
        [float(r[6]) for r in rfm_rows],
        "$k",
        "#34d399",
        VISUALS_DIR / "rfm_revenue_by_segment.svg",
    )

    _, ret_rows = outputs["02_returns_and_category_rank_q1"]
    make_bar_svg(
        "Return Rate by Product Category",
        "Percentage of completed order items returned in 2025",
        [r[0] for r in ret_rows],
        [float(r[3]) for r in ret_rows],
        "%",
        "#f87171",
        VISUALS_DIR / "return_rate_by_category.svg",
    )

    print("E-Commerce database, query outputs, and visuals built successfully.")
    for k, (cols, rows) in outputs.items():
        print(f"\n--- {k} ---")
        print(" | ".join(cols))
        for r in rows[:6]:
            print(" | ".join(str(x) for x in r))


if __name__ == "__main__":
    main()
