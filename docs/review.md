# Worked review · Whose invoice is it?

**Decision: reject both suggestions.** These illustrative suggestions are isolated predicates,
never selectable in the service. Both assume the session is valid. Their only task is deciding
whether an existing invoice may be read. The policy requires the active company to match and the
actor to be either the owner or a reviewer there.

Run `python -m boundary.review` from the repository root. It compares the [candidate functions](../boundary/review.py)
to hand-enumerated grants for five sessions and five existing invoices.

| Suggestion | Rule | Correct | Overgrants | Overdenials |
|---|---|---:|---:|---:|
| A | Owner or reviewer | 19/25 | 6 | 0 |
| B | Same company | 20/25 | 5 | 0 |

## Finding A · A role needs a scope

David is a member in North and owns INV-202 in South. With his North session, the name still
matches the owner. Suggestion A grants the read. The expected result is a hidden invoice with
no amount. The same suggestion also treats a reviewer as a reviewer everywhere.

**Impact.** In the toy model, a company boundary disappears for some reads.
Use the tenant bound to the verified session when loading the object. Reading an invoice from
the wrong company must fail even when the person has legitimate access in another session.

## Finding B · Membership alone is insufficient

David in North requests INV-102, which belongs to Alice in North. Suggestion B grants the read
because the company matches. David is neither the owner nor a reviewer there. The expected
result is a hidden invoice with no amount.

**Impact.** An employee could see a colleague's amount. The higher aggregate score still
leaves a confidentiality failure. After scoping the object, require ownership or reviewer access.

## Retest

```sh
python -m unittest -v tests.test_review
python -m unittest -v tests.test_boundary.PolicyTests.test_same_person_different_tenant
python -m boundary matrix
```

The first command pins both failing examples and checks the combined rule against 25 decisions.
The real handler also validates session state and body shape. The full matrix covers both actions,
a missing target and side effects. A wrong grant fails even if the other 59 cases pass.

**Remaining uncertainty.** No claim about the transport or identity provider follows from these
tests. For a real review, request evidence that the adapter binds the correct session and never
copies internal audit reasons into client responses.
