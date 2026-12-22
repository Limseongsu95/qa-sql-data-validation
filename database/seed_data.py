import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path("data/ecommerce_dq.db")
SCHEMA_PATH = Path("database/schema.sql")

CATEGORIES = ["Electronics", "Fashion", "Beauty", "Home", "Books", "Sports"]
TIERS = ["STANDARD", "SILVER", "GOLD", "VIP"]
PAYMENT_METHODS = ["CARD", "BANK_TRANSFER", "KAKAOPAY", "NAVERPAY"]


def init_and_seed(db_path: Path = DB_PATH, inject_defects: bool = True) -> dict:
    """Create SQLite DB, populate clean e-commerce data, and optionally inject 6 known defect types."""
    random.seed(42)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = OFF;")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    cur.executescript(schema_sql)

    base_time = datetime(2026, 1, 1, 9, 0, 0)

    # 1. Seed Users (200)
    users = []
    for uid in range(1, 201):
        created = (base_time + timedelta(days=random.randint(0, 180))).strftime("%Y-%m-%d %H:%M:%S")
        users.append((uid, f"user{uid:03d}@shop.io", f"user_{uid:03d}", random.choice(TIERS), created))
    cur.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?)", users)

    # 2. Seed Products (30)
    products = []
    product_prices = {}
    for pid in range(1, 31):
        price = random.choice([12000, 19000, 29000, 45000, 68000, 120000, 250000])
        product_prices[pid] = price
        products.append((
            pid,
            f"SKU-{pid:04d}",
            f"Product_{pid:02d}",
            random.choice(CATEGORIES),
            price,
            random.randint(20, 500),
        ))
    cur.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", products)

    # 3. Seed Orders (1,000), Order Items, Payments
    orders = []
    order_items = []
    payments = []
    item_id = 1
    payment_id = 1

    paid_order_ids = []
    cancelled_order_ids = []

    for oid in range(1, 1001):
        uid = random.randint(1, 200)
        ordered_at_dt = base_time + timedelta(days=random.randint(181, 350), minutes=random.randint(0, 1440))
        ordered_at = ordered_at_dt.strftime("%Y-%m-%d %H:%M:%S")

        num_items = random.randint(1, 3)
        chosen_products = random.sample(range(1, 31), num_items)
        order_total = 0

        for pid in chosen_products:
            qty = random.randint(1, 4)
            u_price = product_prices[pid]
            order_total += qty * u_price
            order_items.append((item_id, oid, pid, qty, u_price))
            item_id += 1

        status = random.choices(["PAID", "CANCELLED", "PENDING"], weights=[80, 12, 8])[0]
        orders.append((oid, uid, status, order_total, ordered_at))

        paid_at = (ordered_at_dt + timedelta(minutes=random.randint(1, 15))).strftime("%Y-%m-%d %H:%M:%S")
        if status == "PAID":
            payments.append((payment_id, oid, random.choice(PAYMENT_METHODS), order_total, "SUCCESS", paid_at))
            paid_order_ids.append((oid, order_total, paid_at))
            payment_id += 1
        elif status == "CANCELLED":
            payments.append((payment_id, oid, random.choice(PAYMENT_METHODS), order_total, "CANCELLED", paid_at))
            cancelled_order_ids.append((oid, order_total, paid_at))
            payment_id += 1

    cur.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", orders)
    cur.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?, ?)", order_items)
    cur.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)", payments)

    injected_counts = {
        "DQ-01": 0,
        "DQ-02": 0,
        "DQ-03": 0,
        "DQ-04": 0,
        "DQ-05": 0,
        "DQ-06": 0,
    }

    if inject_defects:
        # DQ-01: Duplicate SUCCESS payments (12)
        for oid, amount, paid_at in paid_order_ids[:12]:
            cur.execute(
                "INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)",
                (payment_id, oid, "CARD", amount, "SUCCESS", paid_at),
            )
            payment_id += 1
            injected_counts["DQ-01"] += 1

        # DQ-02: Order total amount mismatch vs SUM(order_items) (15)
        for oid, amount, _ in paid_order_ids[12:27]:
            cur.execute(
                "UPDATE orders SET total_amount = ? WHERE order_id = ?",
                (amount + 15000, oid),
            )
            injected_counts["DQ-02"] += 1

        # DQ-03: Orphan orders referencing non-existent users (8)
        for i in range(8):
            oid = 1001 + i
            fake_uid = 9990 + i
            cur.execute(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                (oid, fake_uid, "PAID", 45000, "2026-12-01 12:00:00"),
            )
            injected_counts["DQ-03"] += 1

        # DQ-04: NULL or blank email in users (10)
        for uid in range(191, 201):
            val = None if uid % 2 == 0 else "   "
            cur.execute("UPDATE users SET email = ? WHERE user_id = ?", (val, uid))
            injected_counts["DQ-04"] += 1

        # DQ-05: Zero or negative quantity in order_items (7)
        for idx, iid in enumerate(range(10, 17)):
            bad_qty = 0 if idx % 2 == 0 else -2
            cur.execute("UPDATE order_items SET quantity = ? WHERE item_id = ?", (bad_qty, iid))
            injected_counts["DQ-05"] += 1

        # DQ-06: Cancelled orders that still have SUCCESS payment (9)
        for oid, amount, paid_at in cancelled_order_ids[:9]:
            cur.execute(
                "UPDATE payments SET status = 'SUCCESS' WHERE order_id = ?",
                (oid,),
            )
            injected_counts["DQ-06"] += 1

    conn.commit()
    conn.close()
    return injected_counts


if __name__ == "__main__":
    counts = init_and_seed()
    print(f"[DONE] Database seeded at {DB_PATH}")
    print(f"[INJECTED DEFECTS] {counts}")
