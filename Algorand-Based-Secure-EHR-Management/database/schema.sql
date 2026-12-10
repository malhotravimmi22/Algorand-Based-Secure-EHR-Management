-- PostgreSQL 14.9 schema. Store metadata only; never store EHR plaintext or secrets.
CREATE TABLE IF NOT EXISTS patients (
    patient_id VARCHAR(64) PRIMARY KEY,
    email VARCHAR(320) UNIQUE NOT NULL,
    display_name VARCHAR(200),
    password_salt_hex VARCHAR(64) NOT NULL,
    password_hash_hex VARCHAR(128) NOT NULL,
    consent_status VARCHAR(32) NOT NULL DEFAULT 'not_granted',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hospitals (
    hospital_id VARCHAR(64) PRIMARY KEY,
    hospital_name VARCHAR(250) NOT NULL,
    registration_number VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(320) UNIQUE NOT NULL,
    address TEXT,
    password_salt_hex VARCHAR(64) NOT NULL,
    password_hash_hex VARCHAR(128) NOT NULL,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ehr_records (
    record_id UUID PRIMARY KEY,
    patient_id VARCHAR(64) NOT NULL REFERENCES patients(patient_id),
    created_by_hospital_id VARCHAR(64) REFERENCES hospitals(hospital_id),
    ipfs_cid VARCHAR(128) NOT NULL,
    ciphertext_sha256 CHAR(64) NOT NULL,
    plaintext_sha256 CHAR(64),
    encryption_algorithm VARCHAR(32) NOT NULL DEFAULT 'AES-256-GCM',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS consent_events (
    consent_event_id BIGSERIAL PRIMARY KEY,
    patient_id VARCHAR(64) NOT NULL REFERENCES patients(patient_id),
    hospital_id VARCHAR(64) NOT NULL REFERENCES hospitals(hospital_id),
    action VARCHAR(16) NOT NULL CHECK (action IN ('GRANT', 'REVOKE', 'EXPIRE')),
    expires_at TIMESTAMPTZ,
    algorand_txid VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_events (
    audit_event_id BIGSERIAL PRIMARY KEY,
    actor_type VARCHAR(16) NOT NULL CHECK (actor_type IN ('PATIENT', 'HOSPITAL', 'SYSTEM')),
    actor_id VARCHAR(64),
    event_type VARCHAR(80) NOT NULL,
    resource_reference VARCHAR(160),
    outcome VARCHAR(24) NOT NULL,
    algorand_txid VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ehr_records_patient_created
    ON ehr_records(patient_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_consent_events_pair_created
    ON consent_events(patient_id, hospital_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_events_actor_created
    ON audit_events(actor_type, actor_id, created_at DESC);
