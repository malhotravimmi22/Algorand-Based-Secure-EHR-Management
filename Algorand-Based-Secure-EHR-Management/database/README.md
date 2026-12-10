# PostgreSQL persistence layer

This folder defines the PostgreSQL 14.9 metadata schema and a small `psycopg2` connection helper.

- `schema.sql` creates patient and hospital account metadata tables, EHR metadata, consent events, and audit events.
- `connection.py` opens a connection using `DATABASE_URL` or the `POSTGRES_*` environment variables.

**Integration status:** patient and hospital registration/authentication use `database/repositories.py` when `EHR_STORAGE_BACKEND=postgres`. The default is `memory` for dependency-free unit tests and simple demonstrations. Docker Compose sets the backend to `postgres`. Session tokens remain in process memory and are lost when the API restarts. The EHR metadata, consent-event, and audit-event tables are schema foundations; their workflows are not yet wired to API operations.

Do not store plaintext EHR files, AES keys, mnemonics, passwords, or tokens in PostgreSQL. Password hashes and salts are metadata credentials; production deployments should use a reviewed password-hashing policy, account verification, least-privilege database roles, backups, and audit controls.
