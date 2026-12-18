"""Compare real requests with an explicit, independently specified answer key."""

from contextlib import closing
from itertools import product

from .fixtures import INVOICES, MEMBERS, seed
from .service import handle, open_store

# Allowed invoice numbers, enumerated from the business requirements.
# Each list describes a fresh fixture, not a sequence of mutations.
READ = {
    ("North", "David"): {101},
    ("North", "Alice"): {101, 102, 103},
    ("North", "Mira"): {103},
    ("South", "David"): {201, 202},
    ("South", "Ken"): {201},
}
APPROVE = {
    ("North", "David"): set(),
    ("North", "Alice"): {101},
    ("North", "Mira"): set(),
    ("South", "David"): {201},
    ("South", "Ken"): set(),
}
CONFLICT = {("North", "Alice", 103)}
TARGETS = (101, 102, 103, 201, 202, 999)


def expected(tenant, actor, action, number):
    if action == "approve" and (tenant, actor, number) in CONFLICT:
        return "conflict"
    allowed = READ if action == "read" else APPROVE
    return "ok" if number in allowed[tenant, actor] else "not_found"


def evaluate():
    rows = []
    for action, (tenant, actor, role), number in product(("read", "approve"), MEMBERS, TARGETS):
        target = f"INV-{number}"
        invoice = next((item for item in INVOICES if item[0] == target), None)
        with closing(open_store()) as db:
            tokens = seed(db)
            result = handle(db, tokens[tenant, actor], {"action": action, "invoice": target})
            reason = db.execute("SELECT reason FROM audit").fetchone()[0]
            after = db.execute("SELECT * FROM invoices ORDER BY id").fetchall()

        want = expected(tenant, actor, action, number)
        wanted_state = [
            (*i[:4], actor) if i[0] == target and action == "approve" and want == "ok" else i
            for i in INVOICES
        ]
        correct_state = [tuple(i) for i in after] == wanted_state
        want_cents = invoice[3] if action == "read" and want == "ok" else None
        correct_data = result.cents == want_cents
        rows.append({
            "actor": actor, "tenant": tenant, "role": role, "action": action,
            "invoice": target, "owner": invoice[2] if invoice else None,
            "company": invoice[1] if invoice else None,
            "expected": want, "actual": result.status, "reason": reason,
            "data_ok": correct_data, "state_ok": correct_state,
            "passed": result.status == want and correct_data and correct_state,
        })
    return rows
