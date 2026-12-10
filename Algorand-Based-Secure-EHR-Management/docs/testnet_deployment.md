# Algorand TestNet consent-app deployment

This procedure deploys the PyTeal patient-consent application to **Algorand TestNet**. It is an explicit researcher-operated step; CI does not deploy contracts and importing the SDK client does not contact Algod.

## 1. Prepare a dedicated TestNet deployer

Create or use a dedicated research account with TestNet funds. Do not use a personal MainNet account. Keep its mnemonic in a local secret manager or shell environment; never put it in Git, issue trackers, notebooks, screenshots, or chat.

Configure the following variables in your local, untracked `.env` or shell:

```bash
export ALGORAND_NETWORK=testnet
export ALGORAND_ALGOD_ADDRESS="https://testnet-api.4160.nodely.dev"
export ALGORAND_ALGOD_TOKEN=""
export ALGORAND_SENDER_MNEMONIC="YOUR LOCAL TESTNET DEPLOYER MNEMONIC"
```

The endpoint above is the Nodely TestNet Algod endpoint. Provider availability, rate limits, and terms can change; consult the provider status/documentation before a long benchmark.

## 2. Install the pinned project dependencies

From the project directory, using the pinned Python environment:

```bash
python -m pip install -r requirements.txt
```

## 3. Verify node connectivity before deployment

The browser status endpoint is a read-only status check. From the project computer, run:

```bash
curl https://testnet-api.4160.nodely.dev/v2/status
```

A JSON response containing `last-round` confirms the status endpoint is reachable. The project-level check below additionally verifies that the configured Algod endpoint can resolve a deployed application.

## 4. Deploy the consent application

From the project directory:

```bash
python scripts/deploy_consent_app.py
```

On successful confirmation, the script prints the application ID, application address, transaction ID, and confirmed round. It does not print the mnemonic or Algod token.

Copy the printed application ID into your local `.env`:

```dotenv
ALGORAND_CONSENT_APP_ID=YOUR_DEPLOYED_APPLICATION_ID
```

Restart the API process after changing environment variables.

## 5. Fund the application account for box storage

The application account must hold sufficient Algo to satisfy minimum-balance requirements before it creates consent boxes. The contract documentation estimates **34,500 microAlgos per consent box** for the current key/value sizes; treat this as a planning estimate and verify the live protocol requirement before funding. The deploy script deliberately does not send payments.

Use a trusted wallet or your own reviewed funding script to send TestNet Algo to the application address printed by the deployment script. Keep a reserve for transaction fees and any additional box/storage requirements.

## 6. Bind wallets and test consent

Bind the patient's and hospital's Algorand addresses through the application's authenticated wallet-binding flow. The patient wallet must sign grant/revoke application-call transactions locally. Submit the base64-encoded signed transaction to `POST /consent/transactions`; the API validates the authenticated patient's wallet, target application, operation, hospital address, and exact consent-box reference before forwarding it to Algod.

For EHR retrieval, the API requires a hospital session, both wallet bindings, a configured consent app ID, and a successful on-chain consent check. Use synthetic EHR files only.

## 7. Verify the deployed application (read-only)

After setting `ALGORAND_NETWORK=testnet`, `ALGORAND_ALGOD_ADDRESS`,
`ALGORAND_ALGOD_TOKEN`, and `ALGORAND_CONSENT_APP_ID` in the local
untracked `.env`, run:

```bash
python scripts/check_testnet_consent_app.py
```

This read-only smoke check queries the configured Algod node, confirms that
the application ID resolves, derives the application address, and reports
the application account balance and minimum balance. It does not sign,
submit, fund, grant, revoke, or read patient data. A successful result proves
only endpoint connectivity and application existence—not that a consent
transaction or the full EHR workflow works.

## 8. Safety and research reporting

- Use TestNet only for this procedure. The deployment helper is restricted to TestNet.
- Never share a mnemonic, private key, API token, or populated `.env`.
- Do not put patient names, ABHA IDs, diagnoses, or EHR content on-chain.
- Do not upload plaintext EHR files to IPFS. The application stores encrypted content only.
- TestNet confirmation demonstrates a test deployment, not production readiness or legal consent compliance.
- Record the deployed app ID, source commit, deployment date, network, transaction ID, and node/provider details in your experiment log. Do not report simulation metrics as live TestNet measurements.
