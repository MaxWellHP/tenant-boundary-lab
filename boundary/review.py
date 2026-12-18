"""Grade two fictional code-review suggestions against the read contract.

These are isolated Boolean exercises. The invoice service never calls them.
"""

from .fixtures import INVOICES, MEMBERS
from .matrix import READ


def candidate_a(same_company, owner, reviewer):
    return owner or reviewer


def candidate_b(same_company, owner, reviewer):
    return same_company


def score(candidate):
    errors = []
    for company, actor, role in MEMBERS:
        for invoice, tenant, creator, _, _ in INVOICES:
            predicted = candidate(company == tenant, actor == creator, role == "reviewer")
            allowed = int(invoice[4:]) in READ[company, actor]
            if predicted != allowed:
                errors.append((company, actor, invoice, "overgrant" if predicted else "overdeny"))
    return errors


def main():
    total = len(MEMBERS) * len(INVOICES)
    for name, candidate in (("A", candidate_a), ("B", candidate_b)):
        errors = score(candidate)
        print(f"Suggestion {name}: {total - len(errors)}/{total} correct")
        for company, actor, invoice, issue in errors:
            print(f"  {company:5} / {actor:5} / {invoice}  {issue}")
    print("Check the real service with python -m boundary matrix")


if __name__ == "__main__":
    main()
