-- Portal schema and seed data.
-- portal_users: agents only (the Stage 1 SQLi is scoped here). Legacy store
-- with plaintext passwords, consistent with /static/legacy/portal_login.py.bak.
-- staff: the supervisor account, hashed; populated by init-db from config.

DROP TABLE IF EXISTS notes;
DROP TABLE IF EXISTS shipments;
DROP TABLE IF EXISTS portal_users;
DROP TABLE IF EXISTS staff;

CREATE TABLE portal_users (
    id            INTEGER PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    password      TEXT NOT NULL,
    display_name  TEXT NOT NULL
);

CREATE TABLE staff (
    id            INTEGER PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL DEFAULT ''
);

CREATE TABLE shipments (
    id           INTEGER PRIMARY KEY,
    code         TEXT UNIQUE NOT NULL,
    status       TEXT NOT NULL,
    origin       TEXT NOT NULL,
    destination  TEXT NOT NULL,
    eta          TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);

CREATE TABLE notes (
    id           INTEGER PRIMARY KEY,
    shipment_id  INTEGER NOT NULL REFERENCES shipments(id),
    author       TEXT NOT NULL,
    body         TEXT NOT NULL,
    reviewed     INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL
);

INSERT INTO portal_users (username, password, display_name) VALUES
    ('agent01', 'Shipp1ng-Autumn26', 'Dana Okafor'),
    ('agent02', 'Transit!0ctober',   'Marcus Feld'),
    ('agent03', 'Depot-Nair-2026',   'Priya Nair');

-- init-db overwrites the username and sets the password hash from config.
INSERT INTO staff (id, username, password_hash) VALUES (1, 'supervisor', '');

INSERT INTO shipments (code, status, origin, destination, eta, updated_at) VALUES
    ('MRD-48213', 'In transit',   'Newark, NJ',    'Columbus, OH',   '2026-12-03', '2026-11-29 14:02'),
    ('MRD-48217', 'At hub',       'Laredo, TX',    'Phoenix, AZ',    '2026-12-02', '2026-11-29 09:31'),
    ('MRD-48220', 'Out for delivery', 'Oakland, CA', 'Reno, NV',     '2026-11-30', '2026-11-30 07:12'),
    ('MRD-48225', 'Delivered',    'Savannah, GA',  'Charlotte, NC',  '2026-11-28', '2026-11-28 16:45');

INSERT INTO notes (shipment_id, author, body, reviewed, created_at) VALUES
    (1, 'agent01', 'Customer requested a signature on delivery.', 1, '2026-11-29 14:05'),
    (2, 'agent03', 'Pallet re-wrapped at the Laredo hub; weight re-verified.', 1, '2026-11-29 09:40');
