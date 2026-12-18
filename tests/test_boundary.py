import sqlite3
import unittest

from boundary.fixtures import seed
from boundary.matrix import evaluate
from boundary.service import Reply, handle, open_store


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.db = open_store()
        self.addCleanup(self.db.close)
        self.now = 1000
        tokens = seed(self.db, clock=lambda: self.now)
        self.member = tokens["North", "David"]
        self.alice = tokens["North", "Alice"]
        self.south = tokens["South", "David"]

    def send(self, token, action="read", number="101", **extra):
        body = {"action": action, "invoice": "INV-" + number, **extra}
        return handle(self.db, token, body, clock=lambda: self.now)

    def snapshot(self):
        return [tuple(row) for row in self.db.execute("SELECT * FROM invoices ORDER BY id")]

    def test_owner_can_read_but_cannot_approve(self):
        self.assertEqual(self.send(self.member), Reply("ok", 12500))
        self.assertEqual(self.send(self.member, "approve"), Reply("not_found"))

    def test_identity_is_not_a_request_field(self):
        for claim in ({"username": "Alice"}, {"tenant": "South"}, {"role": "reviewer"},
                      {"is_admin": True}, {"is_admin": "False"}, {"actor": "Alice"}):
            with self.subTest(claim=claim):
                self.assertEqual(self.send(self.member, number="102", **claim), Reply("bad_request"))
        self.assertEqual(self.send(self.member, number="102"), Reply("not_found"))

    def test_hidden_and_missing_give_identical_replies(self):
        for number in ("102", "201", "999"):
            self.assertEqual(self.send(self.member, number=number), Reply("not_found"))

    def test_same_person_different_tenant(self):
        self.assertEqual(self.send(self.member, "approve", "201"), Reply("not_found"))
        self.assertEqual(self.send(self.south, "approve", "201"), Reply("ok"))
        self.assertEqual(self.send(self.south, "read", "101"), Reply("not_found"))

    def test_reviewer_cannot_approve_own_invoice(self):
        before = self.snapshot()
        self.assertEqual(self.send(self.alice, "approve", "102"), Reply("not_found"))
        self.assertEqual(self.snapshot(), before)

    def test_approval_is_a_single_transition(self):
        self.assertEqual(self.send(self.alice, "approve"), Reply("ok"))
        after = self.snapshot()
        self.assertEqual(after[0][-1], "Alice")
        self.assertEqual(self.send(self.alice, "approve"), Reply("conflict"))
        self.assertEqual(self.snapshot(), after)
        self.assertEqual(self.send(self.member), Reply("ok", 12500))

    def test_expiry_boundary(self):
        self.now += 3599
        self.assertEqual(self.send(self.member), Reply("ok", 12500))
        self.now += 1
        self.assertEqual(self.send(self.member), Reply("unauthenticated"))

    def test_revoked_session(self):
        with self.db:
            self.db.execute("UPDATE sessions SET revoked=1 WHERE actor='David' AND tenant='North'")
        self.assertEqual(self.send(self.member), Reply("unauthenticated"))
        self.assertEqual(self.send(self.south, number="201"), Reply("ok", 7750))

    def test_role_changes_apply_to_existing_sessions(self):
        self.assertEqual(self.send(self.alice), Reply("ok", 12500))
        with self.db:
            self.db.execute("UPDATE memberships SET role='member' WHERE actor='Alice'")
        self.assertEqual(self.send(self.alice), Reply("not_found"))
        self.assertEqual(self.send(self.alice, "approve"), Reply("not_found"))
        self.assertEqual(self.send(self.alice, number="102"), Reply("ok", 8400))

    def test_disabled_account_cannot_use_live_session(self):
        with self.db:
            self.db.execute("UPDATE memberships SET active=0 WHERE actor='Alice'")
        self.assertEqual(self.send(self.alice, "approve"), Reply("unauthenticated"))

    def test_invalid_session_before_body_validation(self):
        for token in (None, False, "", "Alice", "0" * 64, ["session"]):
            self.assertEqual(handle(self.db, token, None), Reply("unauthenticated"))
        self.assertEqual(self.send("0" * 64), Reply("unauthenticated"))

    def test_invalid_inputs_never_write_invoices(self):
        before = self.snapshot()
        for body in (None, {}, [], {"invoice": "INV-101"}, {"action": "read"},
                     {"action": ["read"], "invoice": "INV-101"},
                     {"action": "approve", "invoice": True},
                     {"action": "delete", "invoice": "INV-101"},
                     {"action": "approve", "invoice": "INV-101\n"},
                     {"action": "approve", "invoice": "INV-１０１"}):
            with self.subTest(body=body):
                reply = handle(self.db, self.alice, body, clock=lambda: self.now)
                self.assertEqual(reply, Reply("bad_request"))
        self.assertEqual(self.snapshot(), before)

    def test_audit_records_decisions_without_raw_secrets(self):
        self.send(self.member)
        self.send(self.member, number="102")
        self.send(self.member, username="sensitive sentinel")
        self.send(None)
        audit = [tuple(row) for row in self.db.execute("SELECT * FROM audit ORDER BY seq")]
        self.assertEqual([a[-1] for a in audit],
                         ["owner", "private", "invalid_body", "invalid_session"])
        self.assertNotIn("sensitive sentinel", repr(audit))
        self.assertNotIn(self.member, repr(audit))
        self.assertNotIn("12500", repr(audit))
        self.assertIsNone(audit[-1][3])

    def test_audit_failure_rolls_back_approval(self):
        before = self.snapshot()
        self.db.execute("""CREATE TRIGGER stop_log BEFORE INSERT ON audit
                           BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "audit unavailable"):
            self.send(self.alice, "approve")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.db.in_transaction)


class MatrixTests(unittest.TestCase):
    def test_complete_grid_and_state(self):
        rows = evaluate()
        cases = {(r["tenant"], r["actor"], r["invoice"], r["action"]) for r in rows}
        self.assertEqual(len(cases), 60)
        self.assertEqual(len(rows), len(cases))
        self.assertEqual(sum(r["actual"] == "ok" for r in rows), 10)
        self.assertEqual(sum(r["actual"] == "conflict" for r in rows), 1)
        self.assertEqual([r for r in rows if not r["passed"]], [])
