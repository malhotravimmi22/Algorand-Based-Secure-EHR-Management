# Hospital institutional verification workflow

## Current prototype boundary

Hospital registration is self-declared and defaults to `pending`. The EHR retrieval route checks that the hospital status is `verified`, but the repository does not provide a trusted accreditation authority or an authenticated administrative approval portal. A status value alone is not evidence of legal registration.

## Required institutional review

Before setting a hospital to `verified`, an authorized institutional reviewer must independently validate the hospital against the applicable authoritative registry or licensing authority. Record the issuing authority, verification reference, review timestamp, reviewer identity, and a concise decision note in the verification metadata fields introduced by migration `003_hospital_verification_evidence.sql`.

Allowed states are:

- `pending`: evidence not yet reviewed.
- `verified`: authoritative evidence reviewed and accepted.
- `rejected`: evidence failed review.
- `suspended`: previously accepted status temporarily withdrawn.

The migration intentionally does not expose a public endpoint to set these fields. Do not add a self-service verification action or trust a registration number supplied by the hospital without independent validation. Implement administrative approval only after selecting an institutional identity provider, reviewer authorization model, audit requirements, and evidence-retention policy.

## Wallet binding

Wallet challenge-response proves control of an Algorand private key only. Bind the hospital wallet only after the institutional account has passed the independent verification workflow. Do not treat wallet ownership as hospital accreditation.

## Production requirements

Use role-based administrative access, multi-factor authentication, separation of duties, immutable review logs, periodic re-verification, suspension/revocation procedures, and secure evidence retention. Do not store sensitive identity documents in public GitHub or IPFS.
