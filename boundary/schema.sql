PRAGMA foreign_keys = ON;

CREATE TABLE memberships (
    tenant TEXT NOT NULL,
    actor TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('member', 'reviewer')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    PRIMARY KEY (tenant, actor)
);
CREATE TABLE sessions (
    digest BLOB PRIMARY KEY NOT NULL,
    tenant TEXT NOT NULL,
    actor TEXT NOT NULL,
    expires INTEGER NOT NULL,
    revoked INTEGER NOT NULL DEFAULT 0 CHECK (revoked IN (0, 1)),
    FOREIGN KEY (tenant, actor) REFERENCES memberships(tenant, actor)
);
CREATE TABLE invoices (
    id TEXT PRIMARY KEY NOT NULL,
    tenant TEXT NOT NULL,
    owner TEXT NOT NULL,
    cents INTEGER NOT NULL CHECK (cents > 0),
    approved_by TEXT,
    FOREIGN KEY (tenant, owner) REFERENCES memberships(tenant, actor),
    FOREIGN KEY (tenant, approved_by) REFERENCES memberships(tenant, actor),
    CHECK (approved_by IS NULL OR approved_by <> owner)
);
CREATE TABLE audit (
    seq INTEGER PRIMARY KEY,
    at INTEGER NOT NULL,
    tenant TEXT,
    actor TEXT,
    action TEXT,
    target TEXT,
    result TEXT NOT NULL,
    reason TEXT NOT NULL
);
