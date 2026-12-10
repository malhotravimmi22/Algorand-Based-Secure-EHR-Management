# PostgreSQL persistence layer

This folder defines the PostgreSQL 14.9 metadata schema and a small `psycopg2` connection helper.

- `schema.sql` creates patient and hospital account metadata tables, EHR metadata, consent events, and audit events.
- `connection.py` opens a connection using `DATABASE_URL` or the `POSTGRES_*` environment variables.

**Integration status:** the existing Flask registration and authentication modules still use in-memory demonstration dictionaries. They do not yet read from or write to these PostgreSQL tables. The schema and helper are foundations, not proof of end-to-end persistence. Do not claim database-backed registration until repository tests cover the integration.

Do not store plaintext EHR files, AES keys, mnemonics, passwords, or tokens in PostgreSQL. Password hashes and salts are metadata credentials; production deployments should use a reviewed password-hashing policy, account verification, least-privilege database roles, backups, and audit controls.
