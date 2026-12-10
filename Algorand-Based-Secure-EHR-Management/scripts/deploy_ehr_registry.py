"""Deploy the separate EHR integrity registry to Algorand TestNet."""
from __future__ import annotations

import os
import sys

from algosdk import logic
from dotenv import load_dotenv

from blockchain.ehr_registry_client import AlgorandEHRRegistryClient


def main() -> int:
    load_dotenv()
    if os.environ.get("ALGORAND_NETWORK", "testnet").strip().lower() != "testnet":
        raise SystemExit("This research deployment helper is restricted to TestNet.")
    client = AlgorandEHRRegistryClient()
    print("Deploying EHR integrity registry to the configured Algorand TestNet...")
    result = client.deploy()
    app_id = result["application_id"]
    print("\nDeployment confirmed.")
    print(f"Registry application ID: {app_id}")
    print(f"Registry application address: {logic.get_application_address(app_id)}")
    print(f"Transaction ID: {result['txid']}")
    print(f"Confirmed round: {result.get('confirmed_round')}")
    print("\nAdd this to your local, untracked .env:")
    print(f"ALGORAND_EHR_REGISTRY_APP_ID={app_id}")
    print("Fund the application account for each record box before registering records.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError) as exc:
        print(f"Registry deployment failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
