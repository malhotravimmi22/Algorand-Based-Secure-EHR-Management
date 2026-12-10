"""Optional Algorand TestNet audit anchoring helper."""
import base64
import os
from algosdk import account, mnemonic
from algosdk.v2client import algod
from algosdk.transaction import PaymentTxn, wait_for_confirmation

def anchor_metadata(cid: str, digest: str) -> dict:
    address = os.environ["ALGORAND_ALGOD_ADDRESS"]
    token = os.environ.get("ALGORAND_ALGOD_TOKEN", "")
    phrase = os.environ["ALGORAND_SENDER_MNEMONIC"]
    private_key = mnemonic.to_private_key(phrase)
    sender = account.address_from_private_key(private_key)

    client = algod.AlgodClient(token, address)
    params = client.suggested_params()
    note = f"EHRv1|{cid}|{digest}".encode("utf-8")
    if len(note) > 1000:
        raise ValueError("Transaction note exceeds Algorand note limit")

    txn = PaymentTxn(sender, params, sender, 0, note=note)
    signed = txn.sign(private_key)
    txid = client.send_transaction(signed)
    confirmed = wait_for_confirmation(client, txid, 8)
    return {"txid": txid, "confirmed_round": confirmed.get("confirmed-round")}
