"""The trust boundary: an opaque session plus an untrusted request body."""

import hashlib
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Reply:
    status: str
    cents: int | None = None


def open_store():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf8"))
    return db


def resolve(db, token, now):
    if type(token) is not str or not re.fullmatch("[0-9a-f]{64}", token):
        return None
    digest = hashlib.sha256(token.encode("ascii")).digest()
    # A session binds one tenant. Read the current role on every decision.
    return db.execute(
        """SELECT m.tenant, m.actor, m.role
           FROM sessions s JOIN memberships m USING (tenant, actor)
           WHERE s.digest = ? AND s.expires > ? AND NOT s.revoked AND m.active""",
        (digest, now),
    ).fetchone()


def valid(body):
    # Only decoded, plain JSON objects are in scope.
    return (
        type(body) is dict
        and body.keys() == {"action", "invoice"}
        and type(body["action"]) is str
        and body["action"] in ("read", "approve")
        and type(body["invoice"]) is str
        and re.fullmatch(r"INV-[0-9]{3}", body["invoice"]) is not None
    )


def decide(db, user, action, target):
    invoice = db.execute(
        "SELECT owner, cents, approved_by FROM invoices WHERE tenant = ? AND id = ?",
        (user["tenant"], target),
    ).fetchone()
    hidden = Reply("not_found")
    if invoice is None:
        return hidden, "outside_scope"

    owner = invoice["owner"] == user["actor"]
    reviewer = user["role"] == "reviewer"
    if action == "read":
        if owner or reviewer:
            return Reply("ok", invoice["cents"]), "owner" if owner else "reviewer"
        return hidden, "private"

    if action != "approve" or not reviewer:
        return hidden, "role_required"
    if owner:
        return hidden, "self_approval"

    # The state predicate belongs in the write as well as the policy.
    updated = db.execute(
        """UPDATE invoices SET approved_by = ?
           WHERE tenant = ? AND id = ? AND owner <> ? AND approved_by IS NULL""",
        (user["actor"], user["tenant"], target, user["actor"]),
    )
    if updated.rowcount != 1:
        return Reply("conflict"), "already_approved"
    return Reply("ok"), "approved"


def handle(db, token, body, *, clock=time.time):
    """Run on a dedicated idle connection. The clock is server-supplied.

    A storage failure propagates; the caller must fail the request. Only return
    success after the decision, any write and its audit record have committed.
    """
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = int(clock())
        user = resolve(db, token, now)
        action = target = None
        if user is None:
            reply, reason = Reply("unauthenticated"), "invalid_session"
        elif not valid(body):
            reply, reason = Reply("bad_request"), "invalid_body"
        else:
            action, target = body["action"], body["invoice"]
            reply, reason = decide(db, user, action, target)

        db.execute(
            """INSERT INTO audit(at, tenant, actor, action, target, result, reason)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (now, user and user["tenant"], user and user["actor"],
             action, target, reply.status, reason),
        )
    return reply
