# Threat model and design decisions

## What must stay true?

1. Invoice amounts stay inside the active company and its read policy.
2. Only an active reviewer in that company can approve someone else's pending invoice.
3. No denied request changes an invoice. A successful approval and its event commit together.
4. A client cannot turn an identity claim in a request into a server-side identity.

The caller can choose the request body and present any token. A legitimate user may hold sessions
in two companies. The caller cannot directly edit the store, code, clock or session issuer.
The code consumes already decoded JSON values. The public application boundary is `handle`.
Anyone who can execute Python inside the process already controls this lab.

```text
Untrusted caller                  Trusted process
 token + {action, invoice} -----> handle()
                                  |-- resolve token digest + live membership
                                  |-- validate exact request shape
                                  |-- query by active company AND invoice ID
                                  |-- apply role, ownership and state rules
                                  |-- write internal event in same transaction
 status + optional cents <------- commit
```

## What could go wrong?

| Threat | Control | Reproducible check in tests/test_boundary.py |
|---|---|---|
| A member claims another employee's name, company or role | Reject extra fields. Look up the actor using only a valid token. | `test_identity_is_not_a_request_field` |
| A real reviewer uses their role in the wrong company | Session binds one membership. Scope SQL reads and writes to that company. | `test_same_person_different_tenant` |
| A member reads a colleague's amount | Require ownership or reviewer status. Return the same public reply for hidden and missing objects. | `test_hidden_and_missing_give_identical_replies` |
| A reviewer approves their own bill | Check the owner in the policy, conditional write and database constraint. | `test_reviewer_cannot_approve_own_invoice` |
| A demoted reviewer keeps an old session | Resolve current role and active flag on each call. Check expiry and revocation. | `test_role_changes_apply_to_existing_sessions` |
| A repeated approval overwrites the first | Restrict the write to pending rows and check the affected row count. | `test_approval_is_a_single_transition` |
| The audit store fails during approval | Roll back the transaction and propagate the error. | `test_audit_failure_rolls_back_approval` |

## Data handling and limits

- Each fixture token has 32 random bytes encoded as hex. SQLite stores its SHA-256 digest.
  The demo keeps the raw token in process memory. This is a high-entropy bearer token, not a
  password. Possession of a stolen live token can still grant access until revocation or expiry.
- A disabled membership blocks use while disabled. Re-enabling it can restore an unexpired,
  unrevoked session. Permanent invalidation requires revocation. The lab does not implement
  password verification, MFA, token transport, device binding or a session management UI.
- The audit table stores time, verified identity, validated operation and target, result and
  reason. The internal reason can reveal sensitive context. Keep it out of caller replies.
  Unknown fields and raw tokens are omitted. Logs are local, mutable and lost on exit.
- `not_found` equalizes the reply fields. Timing and other side channels are not measured.
  Conflicts are visible only to an eligible reviewer. Only synthetic fixture metadata appears
  in the published report. Never substitute real invoice or session data.
- Each request expects an idle, dedicated SQLite connection. A database exception must end the
  operation as a failure in any adapter. There is no distributed concurrency model, durability
  guarantee, multi-process load test, external payment or HTTP parser. A future adapter would
  need request size limits, duplicate-key rejection, generic error responses and separate tests.
- The matrix checks the stated examples. It cannot establish that the business rules themselves
  are adequate. Revisit the read grants when adding a role, tenant or invoice.
