"""Deploy the patient-consent application to an explicitly configured Algorand network.

Credentials are read from environment variables only. This script never prints
mnemonics/tokens and never funds accounts automatically.
"""
from __future__ import annotations

import os
import sys

from algosdk import logic
from dotenv import load_dotenv

from blockchain.algorand_app_client import AlgorandConsentClient


def main() -> int:
    load_dotenv()  # Load the untracked local .env; exported shell values remain supported.
    network = os.environ.get("ALGORAND_NETWORK", "testnet").strip().lower()
    if network != "testnet":
        raise SystemExit(
            "This research deployment helper is restricted to TestNet. "
            "Set ALGORAND_NETWORK=testnet."
        )

    client = AlgorandConsentClient()
    print("Deploying patient-consent application to the configured Algorand TestNet...")
    result = client.deploy()
    app_id = result["application_id"]
    app_address = logic.get_application_address(app_id)

    print("\nDeployment confirmed.")
    print(f"Application ID: {app_id}")
    print(f"Application address: {app_address}")
    print(f"Transaction ID: {result['txid']}")
    print(f"Confirmed round: {result.get('confirmed_round')}")
    print("\nNext steps:")
    print("1. Add this line to your local, untracked .env file:")
    print(f"   ALGORAND_CONSENT_APP_ID={app_id}")
    print("2. Fund the application address on TestNet before creating consent boxes.")
    print("3. Each consent box requires additional minimum balance; see docs/consent_contract.md.")
    print("4. Keep the deployer mnemonic and Algod token private. Never paste them into chat or commit them.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError) as exc:
        print(f"Deployment failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
