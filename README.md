# Tenant Boundary Lab

[![Policy checks](https://github.com/MaxWellHP/tenant-boundary-lab/actions/workflows/check.yml/badge.svg)](https://github.com/MaxWellHP/tenant-boundary-lab/actions/workflows/check.yml)

David works for two companies. He can approve Ken's invoice while acting as a reviewer at South.
Should he still be able to approve it while signed in as a member at North?

**No.** This small Python and SQLite lab makes that decision testable. It also shows why looking up
a role in a trusted database is insufficient when the caller gets to choose whose role to look up.

![Interactive report showing David's North session denied access to Alice's invoice](docs/preview.png)

**[Download the offline report](https://raw.githubusercontent.com/MaxWellHP/tenant-boundary-lab/main/docs/report.html)** · [Raw decisions](docs/matrix.json) · [Threat model](docs/threat-model.md) · [Worked review](docs/review.md) · [Hướng dẫn tiếng Việt](docs/hoc-nhanh.md)

Save the report as HTML and open it locally, or open `docs/report.html` after cloning.
GitHub's source viewer displays markup. The report runs offline with JavaScript enabled.
Switch between **Read** and **Approve**, select any cell, or choose **Tiếng Việt**.
Each cell is a snapshot of a real run against a fresh set of fictional invoices.

## Run it in a minute

Use CPython 3.12+ with its standard SQLite module. No package installation, accounts, keys,
containers, network service or external data are needed after cloning.

```sh
git clone https://github.com/MaxWellHP/tenant-boundary-lab.git
cd tenant-boundary-lab
python -m boundary demo
python -m boundary.review
python -m unittest -v
python -m boundary check
```

The demo keeps one database for six requests. The final two requests exercise a repeated approval.
The CLI shows internal audit reasons for teaching. Clients of the service receive only a status and,
for an authorized read, the amount in cents.

| Session | Request | Public result | Internal reason |
|---|---|---|---|
| David · North | Read 101 | `ok` | owner |
| David · North | Read 102, claiming to be Alice | `bad_request` | invalid_body |
| David · North | Read 102 | `not_found` | private |
| David · North | Approve 201 | `not_found` | outside_scope |
| David · South | Approve 201 | `ok` | approved |
| David · South | Approve 201 again | `conflict` | already_approved |

## Business rules

A tenant is a company. A session belongs to one person in one company. A request contains
exactly an action and an invoice ID, for example `{"action":"read","invoice":"INV-101"}`.
The session token is supplied separately. The fixture builder stands in for a trusted login.

| Action | Member | Reviewer |
|---|---|---|
| Read in active company | Own invoices | All invoices |
| Approve in active company | Never | Another person's pending invoice only |
| Read or approve outside active company | Never | Never |

Session validity, active membership and request shape are checked before accessing an invoice.
A reviewer's authorized second approval returns a conflict. Unauthorized requests do not get
to learn whether an invoice was already approved. [Follow the decision in Python](boundary/service.py).

## Evidence and how to challenge it

- `python -m boundary matrix` checks **5 sessions × 6 targets × 2 actions = 60** cases.
  The sixth target does not exist. [Explicit expected grants](boundary/matrix.py) are separate
  from the service implementation. Every case checks the response, disclosed amount and **all**
  invoice rows after the operation. A wrong decision exits with code 1.
- `python -m boundary.review` grades two deliberately incomplete, fictional read policies on 25
  existing-object cases. Both fail. [Inspect the counterexamples](docs/review.md) before judging
  which answer sounds more convincing.
- [Regression tests](tests/test_boundary.py) exercise invalid claims, disabled memberships,
  expiration, revocation, role changes, duplicate approval and rollback on audit failure.
  [Review tests](tests/test_review.py) pin the two counterexamples.
- `python -m boundary check` rebuilds the evidence in memory and fails on stale JSON or HTML.
  After an intentional policy change, review the contract and tests first, then use
  `python -m boundary report` and inspect the diff. The preview PNG is illustrative and manual.

The initial local run on Windows with Python 3.12.0 passed **18 tests** and **60/60 matrix cases**
(10 successful operations, 49 hidden results and one conflict). The suite includes the matrix.
The [workflow](.github/workflows/check.yml) repeats the tests, demo and evidence check on Linux.

## Scope and provenance

An AI-assisted teaching project built with OpenAI Codex. The people, invoices and competing
suggestions are synthetic. The scores describe two classroom rules, not the performance of any
AI model. No claim is made about independent professional experience, external audits or
production readiness. There is no live login, payment or HTTP endpoint.

The design addresses [OWASP A01:2025](https://top10.owasp.org/2025/0x00_2025-Introduction/)
and [API1:2023 object-level authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/).
These are risk references, not certifications.
