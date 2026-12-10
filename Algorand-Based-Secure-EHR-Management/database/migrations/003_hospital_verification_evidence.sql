-- Migration 003: auditable institutional verification metadata.
-- This migration does not verify accreditation; an authorized institutional
-- reviewer must populate evidence after checking an authoritative source.
ALTER TABLE hospitals
    ADD COLUMN IF NOT EXISTS verification_source VARCHAR(255),
    ADD COLUMN IF NOT EXISTS verification_reference VARCHAR(255),
    ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS verified_by VARCHAR(128),
    ADD COLUMN IF NOT EXISTS verification_notes TEXT;

-- Preserve the existing status vocabulary while making evidence review explicit.
ALTER TABLE hospitals
    ADD CONSTRAINT hospitals_verification_status_check
    CHECK (verification_status IN ('pending', 'verified', 'rejected', 'suspended'))
    NOT VALID;
