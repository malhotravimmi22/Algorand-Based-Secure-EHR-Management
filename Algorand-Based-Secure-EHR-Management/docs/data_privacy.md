# Data privacy and safe research use

## Scope

This repository is an academic research prototype. It is not a certified EHR, a clinical system, or a production security product. Do not use it to store, process, or exchange real patient information.

## Data policy

- Keep the original clinical/research CSV files, Excel workbooks, and private graph-generation scripts on the research team's controlled storage.
- Do not commit patient-level records, clinical datasets, populated benchmark input files, or identifiable data to this public repository.
- Use newly generated synthetic EHR records for public demonstrations and Algorand TestNet experiments. Do not derive public synthetic samples by copying or lightly modifying patient rows.
- Do not place names, ABHA identifiers, diagnoses, contact details, or other identifying/clinical attributes in Algorand transactions.
- Encrypt synthetic EHR payloads before sending them to IPFS. Treat CIDs, hashes, timestamps, and transaction metadata as potentially linkable metadata; encryption does not make metadata private.
- Never commit .env files, mnemonics, private keys, API tokens, encryption keys, or wallet backups.

## Final research graphs

Final graphs may be retained in the research team's private working directory. This repository does not require the original Excel workbook or the original Python plotting source to be published. If graphs are later shared publicly, verify that they contain only approved aggregate, non-sensitive results and that the plotted values match the approved final results. Do not change or regenerate finalized research values merely to satisfy repository structure.

## Reproducibility and reporting

Document the hardware, software versions, workload, transaction type, warm-up policy, repetition count, and measurement method for every reported experiment. Label results accurately as simulation, local-environment measurement, or TestNet observation. Do not present illustrative or simulated values as live network measurements.

The benchmark analyzer and its input schema are documented in [the experiments README](../experiments/README.md). The analyzer processes supplied measurements; it does not create observations.

## Before committing

1. Review staged files and inspect diffs.
2. Confirm no clinical CSV/XLSX, private key, mnemonic, token, populated .env, or patient-level record is staged.
3. Confirm any sample data is synthetic and generated independently.
4. Confirm public benchmark outputs are aggregate and approved for release.
