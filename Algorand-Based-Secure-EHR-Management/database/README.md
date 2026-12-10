# PostgreSQL persistence layer

This folder defines the PostgreSQL 14.9 metadata schema and a small `psycopg2` connection helper.

- `schema.sql` creates patient and hospital account metadata tables, EHR metadata, consent events, and audit events.
- `migrations/002_secure_ehr_access.sql` adds wallet bindings and encrypted EHR key/storage metadata.
- `migrations/003_hospital_verification_evidence.sql` adds fields for an independently reviewed hospital verification decision. It does not perform accreditation checks or create a self-service approval endpoint.
- `connection.py` opens a connection using `DATABASE_URL` or the `POSTGRES_*` environment variables.

**Integration status:** patient and hospital registration/authentication use `database/repositories.py` when `EHR_STORAGE_BACKEND=postgres`. The secure EHR routes persist record metadata and audit events when configured. Bearer sessions remain process-local and are lost on API restart. Apply migrations 002 and 003 after the base schema.

Do not store plaintext EHR files, AES keys, mnemonics, passwords, or tokens in PostgreSQL. Production deployments should use managed key custody, a reviewed password-hashing policy, account verification, least-privilege database roles, backups, and audit controls.
