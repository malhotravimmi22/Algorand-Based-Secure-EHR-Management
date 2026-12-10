"""PyTeal v0.23.0 multi-record EHR integrity registry for Algorand AVM v8.

Stores an opaque 32-byte record key and a value containing SHA-256 digest
(32 bytes) plus an IPFS CID (UTF-8, at most 96 bytes) in application boxes.
No patient identity, ABHA identifier, clinical content, or plaintext is stored.
"""
from __future__ import annotations

import pyteal as pt

AVM_VERSION = 8
RECORD_PREFIX = b"ehr:"


def record_box_name(record_key: bytes) -> bytes:
    """Build a 36-byte box key from a 32-byte opaque record key."""
    if not isinstance(record_key, bytes) or len(record_key) != 32:
        raise ValueError("Record key must be exactly 32 bytes.")
    return RECORD_PREFIX + record_key


def approval_program():
    """Admin registers/updates a record digest; anyone can verify a digest."""
    is_creation = pt.Txn.application_id() == pt.Int(0)
    on_create = pt.Seq(
        pt.App.globalPut(pt.Bytes("admin"), pt.Txn.sender()),
        pt.Approve(),
    )

    is_admin = pt.Txn.sender() == pt.App.globalGet(pt.Bytes("admin"))
    operation = pt.Txn.application_args[0]
    record_key = pt.Concat(pt.Bytes(RECORD_PREFIX), pt.Txn.application_args[1])
    record_key_valid = pt.Len(pt.Txn.application_args[1]) == pt.Int(32)
    digest_valid = pt.Len(pt.Txn.application_args[2]) == pt.Int(32)
    cid_valid = pt.And(
        pt.Len(pt.Txn.application_args[3]) > pt.Int(0),
        pt.Len(pt.Txn.application_args[3]) <= pt.Int(96),
    )

    existing = pt.App.box_get(record_key)
    set_record = pt.Seq(
        pt.Assert(pt.Txn.application_args.length() == pt.Int(4)),
        pt.Assert(is_admin),
        pt.Assert(record_key_valid),
        pt.Assert(digest_valid),
        pt.Assert(cid_valid),
        existing,
        pt.If(existing.hasValue())
        .Then(pt.App.box_put(
            record_key,
            pt.Concat(pt.Txn.application_args[2], pt.Txn.application_args[3]),
        ))
        .Else(
            pt.Seq(
                pt.Assert(pt.App.box_create(record_key, pt.Int(32) + pt.Len(pt.Txn.application_args[3]))),
                pt.App.box_put(
                    record_key,
                    pt.Concat(pt.Txn.application_args[2], pt.Txn.application_args[3]),
                ),
            )
        ),
        pt.Approve(),
    )

    verify_record = pt.Seq(
        pt.Assert(pt.Txn.application_args.length() == pt.Int(4)),
        pt.Assert(record_key_valid),
        pt.Assert(digest_valid),
        pt.Assert(cid_valid),
        existing,
        pt.Assert(existing.hasValue()),
        pt.Assert(existing.value() == pt.Concat(pt.Txn.application_args[2], pt.Txn.application_args[3])),
        pt.Approve(),
    )

    dispatch = pt.Seq(
        pt.Assert(pt.Txn.on_completion() == pt.OnComplete.NoOp),
        pt.Assert(pt.Txn.application_args.length() >= pt.Int(1)),
        pt.If(operation == pt.Bytes("set"))
        .Then(set_record)
        .ElseIf(operation == pt.Bytes("verify"))
        .Then(verify_record)
        .Else(pt.Reject()),
    )

    return pt.Seq(
        pt.If(is_creation)
        .Then(on_create)
        .Else(
            pt.If(pt.Txn.on_completion() == pt.OnComplete.UpdateApplication)
            .Then(pt.Reject())
            .Else(dispatch)
        ),
    )


def clear_state_program():
    return pt.Approve()


if __name__ == "__main__":
    print(pt.compileTeal(approval_program(), pt.Mode.Application, version=AVM_VERSION))
    print("--- CLEAR STATE ---")
    print(pt.compileTeal(clear_state_program(), pt.Mode.Application, version=AVM_VERSION))
