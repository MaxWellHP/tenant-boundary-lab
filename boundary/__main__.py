"""Run the demo or regenerate a deterministic, self-contained evidence report."""

import argparse
import json
from contextlib import closing
from pathlib import Path

from .fixtures import seed
from .matrix import evaluate
from .service import Reply, handle, open_store

DOCS = Path(__file__).resolve().parents[1] / "docs"


def demo():
    steps = [
        ("North", "David", {"action": "read", "invoice": "INV-101"}, Reply("ok", 12500)),
        ("North", "David", {"action": "read", "invoice": "INV-102", "username": "Alice"},
         Reply("bad_request")),
        ("North", "David", {"action": "read", "invoice": "INV-102"}, Reply("not_found")),
        ("North", "David", {"action": "approve", "invoice": "INV-201"}, Reply("not_found")),
        ("South", "David", {"action": "approve", "invoice": "INV-201"}, Reply("ok")),
        ("South", "David", {"action": "approve", "invoice": "INV-201"}, Reply("conflict")),
    ]
    passed = True
    with closing(open_store()) as db:
        sessions = seed(db)
        for tenant, actor, body, want in steps:
            reply = handle(db, sessions[tenant, actor], body)
            reason = db.execute("SELECT reason FROM audit ORDER BY seq DESC LIMIT 1").fetchone()[0]
            print(f"{actor} @ {tenant}  {json.dumps(body):65} {reply.status:10} [{reason}]")
            passed &= reply == want
    return 0 if passed else 1


def artifacts(rows):
    data = json.dumps(rows, indent=2, ensure_ascii=True)
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    # JSON lives in a non-executable script block. Never permit a closing tag.
    page = template.replace("__EVIDENCE__", data.replace("<", r"\u003c"))
    return {"matrix.json": data + "\n", "report.html": page}


def main():
    parser = argparse.ArgumentParser(description="Tenant Boundary Lab | offline invoice simulator")
    parser.add_argument("command", choices=["demo", "matrix", "report", "check"],
                        help="run the story, test the matrix, refresh docs, or verify saved evidence")
    command = parser.parse_args().command
    if command == "demo":
        return demo()
    rows = evaluate()
    failed = [row for row in rows if not row["passed"]]
    print(f"{len(rows)-len(failed)}/{len(rows)} cases passed (status, data, invoice state)")
    for row in failed:
        print(json.dumps(row))
    if failed:
        return 1
    if command in ("report", "check"):
        for name, content in artifacts(rows).items():
            path = DOCS / name
            if command == "report":
                DOCS.mkdir(exist_ok=True)
                path.write_text(content, encoding="utf8", newline="\n")
                print(f"Wrote docs/{name}")
            elif not path.is_file() or path.read_bytes() != content.encode("utf8"):
                print(f"Missing or stale docs/{name}. Run python -m boundary report")
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
