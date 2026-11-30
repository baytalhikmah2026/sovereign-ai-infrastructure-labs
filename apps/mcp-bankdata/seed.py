"""Create Meridian Bank's small demo database for the MCP bankdata server (Lab 72).

Run once at Pod start: python seed.py /data/bank.db
Made-up customers only. Real banks never put real customer data in a lab.
"""

import os
import sqlite3
import sys

CUSTOMERS = [
    ("C-100", "Lena Fischer", "Berlin"),
    ("C-101", "Marco Rossi", "Milan"),
    ("C-102", "Aoife Byrne", "Dublin"),
]
ACCOUNTS = [
    ("ACC-1001", "C-100", "current", "4250.75", "EUR", "open"),
    ("ACC-1002", "C-100", "savings", "18900.00", "EUR", "open"),
    ("ACC-1003", "C-101", "current", "310.20", "EUR", "open"),
    ("ACC-1004", "C-102", "current", "1205.00", "GBP", "frozen"),
]
POLICIES = [
    ("POL-7", "International transfers",
     "Transfers outside the EU cost 0.5% of the amount, at least 5 and at most 50 in the account currency."),
    ("POL-12", "Frozen accounts",
     "A frozen account cannot send money. The customer must visit a branch with an ID document."),
    ("POL-21", "Savings withdrawals",
     "Savings accounts allow three free withdrawals per month; each further withdrawal costs 2 EUR."),
]


def main(path: str) -> None:
    # Always start from a fresh file, so every Pod start gives the same demo data
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.executescript(
        """
        CREATE TABLE customers (id TEXT PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL);
        CREATE TABLE accounts (
            id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL REFERENCES customers(id),
            type TEXT NOT NULL,
            balance TEXT NOT NULL,
            currency TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE policies (code TEXT PRIMARY KEY, title TEXT NOT NULL, text TEXT NOT NULL);
        """
    )
    db.executemany("INSERT INTO customers VALUES (?, ?, ?)", CUSTOMERS)
    db.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?)", ACCOUNTS)
    db.executemany("INSERT INTO policies VALUES (?, ?, ?)", POLICIES)
    db.commit()
    db.close()
    print(f"Seeded {path}: {len(CUSTOMERS)} customers, {len(ACCOUNTS)} accounts, {len(POLICIES)} policies")


if __name__ == "__main__":
    main(sys.argv[1])
