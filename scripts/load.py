"""Load the nine Olist CSVs into a SQLite database.

Usage:  python -I scripts/load.py [--raw data/raw] [--db olist.db]

Stdlib only (csv + sqlite3). Every column is loaded as TEXT exactly as it
appears in the CSV; typing and business logic happen in SQL afterwards, so
the raw layer stays a faithful copy of the source files.
"""
import argparse
import csv
import os
import sqlite3
import sys

TABLES = {
    "customers":            ("olist_customers_dataset.csv",            "customer_id"),
    "geolocation":          ("olist_geolocation_dataset.csv",          None),
    "order_items":          ("olist_order_items_dataset.csv",          "order_id,order_item_id"),
    "order_payments":       ("olist_order_payments_dataset.csv",       "order_id,payment_sequential"),
    "order_reviews":        ("olist_order_reviews_dataset.csv",        None),
    "orders":               ("olist_orders_dataset.csv",               "order_id"),
    "products":             ("olist_products_dataset.csv",             "product_id"),
    "sellers":              ("olist_sellers_dataset.csv",              "seller_id"),
    "category_translation": ("product_category_name_translation.csv",  "product_category_name"),
}


def load_table(con, name, path, pk):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        cols = [c.strip().lstrip("\ufeff") for c in header]
        quoted = ", ".join(f'"{c}" TEXT' for c in cols)
        pk_clause = f", PRIMARY KEY ({pk})" if pk else ""
        con.execute(f'DROP TABLE IF EXISTS "{name}"')
        con.execute(f'CREATE TABLE "{name}" ({quoted}{pk_clause})')
        placeholders = ", ".join("?" * len(cols))
        ins = f'INSERT OR REPLACE INTO "{name}" VALUES ({placeholders})'
        n, batch = 0, []
        for row in reader:
            if len(row) != len(cols):          # defensive: skip malformed lines
                print(f"  ! skipped malformed row {n+1} in {name}", file=sys.stderr)
                continue
            batch.append([v if v != "" else None for v in row])
            n += 1
            if len(batch) >= 20000:
                con.executemany(ins, batch)
                batch.clear()
        if batch:
            con.executemany(ins, batch)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--db", default="olist.db")
    a = ap.parse_args()

    con = sqlite3.connect(a.db)
    con.execute("PRAGMA journal_mode = OFF")
    con.execute("PRAGMA synchronous = OFF")

    print(f"Loading into {a.db}")
    total = 0
    for name, (fn, pk) in TABLES.items():
        path = os.path.join(a.raw, fn)
        if not os.path.exists(path):
            sys.exit(f"missing source file: {path}")
        n = load_table(con, name, path, pk)
        kept = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        flag = "" if kept == n else f"  <- {n - kept} duplicate key(s) collapsed"
        print(f"  {name:22s} read {n:>9,}  stored {kept:>9,}{flag}")
        total += n

    for stmt in (
        "CREATE INDEX IF NOT EXISTS ix_items_order  ON order_items(order_id)",
        "CREATE INDEX IF NOT EXISTS ix_items_seller ON order_items(seller_id)",
        "CREATE INDEX IF NOT EXISTS ix_reviews_order ON order_reviews(order_id)",
        "CREATE INDEX IF NOT EXISTS ix_orders_cust  ON orders(customer_id)",
    ):
        con.execute(stmt)

    con.commit()
    con.close()
    print(f"Done. {total:,} source rows read.")


if __name__ == "__main__":
    main()
