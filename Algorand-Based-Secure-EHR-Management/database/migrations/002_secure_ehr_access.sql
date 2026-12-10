-- Migration 002: wallet bindings and encrypted EHR key metadata.
-- Run after schema.sql. Existing account rows remain unbound until wallets are
-- supplied through an independently verified account-update workflow.
ALTER TABLE patients ADD COLUMN IF NOT EXISTS algorand_address VARCHAR(58);
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS algorand_address VARCHAR(58);
CREATE UNIQUE INDEX IF NOT EXISTS uq_patients_algorand_address
    ON patients(algorand_address) WHERE algorand_address IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_hospitals_algorand_address
    ON hospitals(algorand_address) WHERE algorand_address IS NOT NULL;

ALTER TABLE ehr_records ADD COLUMN IF NOT EXISTS wrapped_data_key_base64 TEXT;
ALTER TABLE ehr_records ADD COLUMN IF NOT EXISTS storage_status VARCHAR(20) NOT NULL DEFAULT 'active';
ALTER TABLE ehr_records ADD COLUMN IF NOT EXISTS original_filename VARCHAR(255);
ALTER TABLE ehr_records ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- Never store EHR plaintext, wallet private keys, mnemonics, or KEKs here.
-- The wrapped key is ciphertext protected by EHR_KEY_ENCRYPTION_KEY.
