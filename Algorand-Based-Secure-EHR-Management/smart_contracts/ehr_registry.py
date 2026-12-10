"""PyTeal v0.23.0 starter for an Algorand AVM v8 EHR metadata registry.

Stores only a 64-byte hexadecimal SHA-256 digest and an IPFS CID in global
application state. It does not store EHR files or implement patient consent.
Compile and test on a local/test network before any deployment.
"""

import pyteal as pt

AVM_VERSION = 8


def approval_program():
    """Create an admin-controlled registry with a set operation."""
    is_creation = pt.Txn.application_id() == pt.Int(0)
    on_create = pt.Seq(
        pt.App.globalPut(pt.Bytes("admin"), pt.Txn.sender()),
        pt.App.globalPut(pt.Bytes("record_hash"), pt.Bytes("")),
        pt.App.globalPut(pt.Bytes("cid"), pt.Bytes("")),
        pt.Approve(),
    )

    is_admin = pt.Txn.sender() == pt.App.globalGet(pt.Bytes("admin"))
    args_valid = pt.Txn.application_args.length() == pt.Int(3)
    digest_valid = pt.Len(pt.Txn.application_args[1]) == pt.Int(64)
    cid_valid = pt.And(
        pt.Len(pt.Txn.application_args[2]) > pt.Int(0),
        pt.Len(pt.Txn.application_args[2]) <= pt.Int(96),
    )

    on_set = pt.Seq(
        pt.Assert(is_admin),
        pt.Assert(args_valid),
        pt.Assert(digest_valid),
        pt.Assert(cid_valid),
        pt.App.globalPut(pt.Bytes("record_hash"), pt.Txn.application_args[1]),
        pt.App.globalPut(pt.Bytes("cid"), pt.Txn.application_args[2]),
        pt.Approve(),
    )

    dispatch = pt.Seq(
        pt.Assert(pt.Txn.on_completion() == pt.OnComplete.NoOp),
        pt.Assert(pt.Txn.application_args.length() >= pt.Int(1)),
        pt.If(pt.Txn.application_args[0] == pt.Bytes("set"))
        .Then(on_set)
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
    """No local state is used by this application."""
    return pt.Approve()


if __name__ == "__main__":
    print(pt.compileTeal(approval_program(), pt.Mode.Application, version=AVM_VERSION))
    print("--- CLEAR STATE ---")
    print(pt.compileTeal(clear_state_program(), pt.Mode.Application, version=AVM_VERSION))
