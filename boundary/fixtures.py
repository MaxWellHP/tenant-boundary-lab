"""Trusted test setup. Names select fixtures in the demo, never in handle()."""

import hashlib
import secrets
import time

MEMBERS = (
    ("North", "David", "member"),
    ("North", "Alice", "reviewer"),
    ("North", "Mira", "member"),
    ("South", "David", "reviewer"),
    ("South", "Ken", "member"),
)
INVOICES = (
    ("INV-101", "North", "David", 12500, None),
    ("INV-102", "North", "Alice", 8400, None),
    ("INV-103", "North", "Mira", 9600, "Alice"),
    ("INV-201", "South", "Ken", 7750, None),
    ("INV-202", "South", "David", 5100, None),
)


def seed(db, *, clock=time.time):
    tokens = {}
    now = int(clock())
    with db:
        db.executemany("INSERT INTO memberships(tenant, actor, role) VALUES (?, ?, ?)", MEMBERS)
        db.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?, ?)", INVOICES)
        for tenant, actor, _ in MEMBERS:
            token = secrets.token_hex(32)
            tokens[tenant, actor] = token
            db.execute(
                "INSERT INTO sessions(digest, tenant, actor, expires) VALUES (?, ?, ?, ?)",
                (hashlib.sha256(token.encode("ascii")).digest(), tenant, actor, now + 3600),
            )
    return tokens
