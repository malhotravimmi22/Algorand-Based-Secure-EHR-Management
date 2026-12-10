"""Read-only smoke check for an already-deployed Algorand TestNet consent app.

This script does not sign, submit, fund, or modify any transaction. It checks
connectivity, application existence, and the application account balance.
"""
from __future__ import annotations

import os
import sys

from algosdk import logic
from algosdk.v2client import algod
from dotenv import load_dotenv


def main() -> int:
    load_dotenv()
    network = os.getenv("ALGORAND_NETWORK", "").strip().lower()
    if network != "testnet":
        print("Refusing to run: set ALGORAND_NETWORK=testnet explicitly.", file=sys.stderr)
        return 2

    address = os.getenv("ALGORAND_ALGOD_ADDRESS", "").strip()
    token = os.getenv("ALGORAND_ALGOD_TOKEN", "")
    app_id_raw = os.getenv("ALGORAND_CONSENT_APP_ID", "").strip()
    if not address or not app_id_raw:
        print(
            "Missing ALGORAND_ALGOD_ADDRESS or ALGORAND_CONSENT_APP_ID.",
            file=sys.stderr,
        )
        return 2
    try:
        app_id = int(app_id_raw)
        if app_id <= 0:
            raise ValueError
    except ValueError:
        print("ALGORAND_CONSENT_APP_ID must be a positive integer.", file=sys.stderr)
        return 2

    try:
        client = algod.AlgodClient(token, address)
        status = client.status()
        app = client.application_info(app_id)
        app_address = logic.get_application_address(app_id)
        account = client.account_info(app_address)
    except Exception as exc:
        # Do not print request headers, tokens, or environment values.
        print(
            f"TestNet smoke check failed ({type(exc).__name__}). "
            "Check the endpoint, token, application ID, and network.",
            file=sys.stderr,
        )
        return 1

    params = app.get("params", {})
    print("Algorand TestNet read-only smoke check: PASS")
    print(f"Application ID: {app_id}")
    print(f"Application address: {app_address}")
    print(f"Application approval program present: {bool(params.get('approval-program'))}")
    print(f"Current round: {status.get('last-round')}")
    print(f"Application account balance: {account.get('amount', 0)} microAlgos")
    print(f"Application account minimum balance: {account.get('min-balance', 0)} microAlgos")
    print(
        "Consent-box funding check: "
        + ("balance is at/above current minimum" if account.get("amount", 0) >= account.get("min-balance", 0)
           else "additional funding may be required")
    )
    print("Note: this does not test patient signatures, consent calls, IPFS, or EHR retrieval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
