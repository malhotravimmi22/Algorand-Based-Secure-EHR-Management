"""PyTeal starter: creator-controlled registry of a record digest and IPFS CID.

This minimal example is for learning. It is not a complete consent-management
contract and must be audited before deployment.
"""
import pyteal as pt

def approval_program():
    is_creation = pt.Txn.application_id() == pt.Int(0)
    on_create = pt.Seq(
        pt.App.globalPut(pt.Bytes("admin"), pt.Txn.sender()),
        pt.App.globalPut(pt.Bytes("record_hash"), pt.Bytes("")),
        pt.App.globalPut(pt.Bytes("cid"), pt.Bytes("")),
        pt.Approve(),
    )
    is_admin = pt.Txn.sender() == pt.App.globalGet(pt.Bytes("admin"))
    has_args = pt.Txn.application_args.length() == pt.Int(2)
    on_update = pt.Seq(
        pt.Assert(is_admin),
        pt.Assert(has_args),
        pt.Assert(pt.Len(pt.Txn.application_args[0]) == pt.Int(64)),
        pt.App.globalPut(pt.Bytes("record_hash"), pt.Txn.application_args[0]),
        pt.App.globalPut(pt.Bytes("cid"), pt.Txn.application_args[1]),
        pt.Approve(),
    )
    on_noop = pt.Reject()
    return pt.Seq(
        pt.If(is_creation).Then(on_create).Else(
            pt.If(pt.Txn.on_completion() == pt.OnComplete.UpdateApplication)
            .Then(pt.Reject())
            .Else(
                pt.If(pt.Txn.application_args.length() > pt.Int(0))
                .Then(
                    pt.If(pt.Txn.application_args[0] == pt.Bytes("set"))
                    .Then(on_update)
                    .Else(on_noop)
                )
                .Else(on_noop)
            )
        )
    )

def clear_state_program():
    return pt.Approve()

if __name__ == "__main__":
    print(pt.compileTeal(approval_program(), pt.Mode.Application, version=8))
    print("--- CLEAR STATE ---")
    print(pt.compileTeal(clear_state_program(), pt.Mode.Application, version=8))
