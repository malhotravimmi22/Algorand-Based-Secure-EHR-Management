"""
Patient consent management smart contract for an Algorand-based EHR prototype.

File: smart_contracts/patient_consent.py
Framework: PyTeal
Target: Algorand AVM v8 (box storage)

Application arguments:
    grant  : [b"grant", hospital_address_32_bytes, expiry_unix_seconds_8_bytes]
    revoke : [b"revoke", hospital_address_32_bytes]
    check  : [b"check", patient_address_32_bytes, hospital_address_32_bytes]

Design:
- A patient wallet (Txn.sender) grants or revokes access for a hospital wallet.
- Consent is represented by a box keyed by patient address + hospital address.
- The box value is an unsigned 64-bit expiry timestamp.
- A hospital access check succeeds only while an unexpired consent box exists.
- Patient records are NOT stored on-chain. Store encrypted records off-chain
  (e.g., IPFS) and anchor only identifiers/hashes and consent events on-chain.

Important deployment notes:
- The application account must be funded sufficiently for box minimum balance.
  For this 72-byte key and 8-byte value, the box MBR is approximately
  34,500 microAlgos (2500 + 400 * (key length + value length)); network fees
  and any other app-account minimum-balance requirements are additional.
- The caller must provide the required transaction fee. This example does not
  implement an atomic-group payment for box funding.
- This contract demonstrates wallet-address consent, not real-world identity
  verification, hospital accreditation, legal consent, or complete EHR security.
- Review and test the contract on a local/test network before deployment.
- Do not publish patient-level records, secrets, mnemonics, or private keys.

Install dependency for local compilation:
    pip install pyteal

Compile:
    python smart_contracts/patient_consent.py
"""

from __future__ import annotations

from pathlib import Path

try:
    import pyteal as pt
except ImportError as exc:  # Keep the source importable for documentation-only review.
    pt = None
    _PYTEAL_IMPORT_ERROR = exc
else:
    _PYTEAL_IMPORT_ERROR = None


AVM_VERSION = 8
CONSENT_PREFIX = b"consent:"


def _require_pyteal():
    if pt is None:
        raise RuntimeError(
            "PyTeal is required to compile this contract. "
            "Install it with: pip install pyteal"
        ) from _PYTEAL_IMPORT_ERROR


def approval_program():
    """Build the PyTeal approval program for patient-controlled consent."""
    _require_pyteal()

    operation = pt.Txn.application_args[0]

    # The consent box key is fixed-length:
    # b"consent:" (8 bytes) + patient address (32) + hospital address (32) = 72 bytes.
    box_name = pt.Concat(
        pt.Bytes(CONSENT_PREFIX),
        pt.Txn.sender(),
        pt.Txn.application_args[1],
    )

    hospital_arg_valid = pt.Len(pt.Txn.application_args[1]) == pt.Int(32)
    patient_arg_valid = pt.Len(pt.Txn.application_args[1]) == pt.Int(32)

    grant_existing_consent = pt.App.box_get(box_name)
    revoke_existing_consent = pt.App.box_get(box_name)

    grant = pt.Seq(
        pt.Assert(pt.Txn.application_args.length() == pt.Int(3)),
        pt.Assert(hospital_arg_valid),
        pt.Assert(pt.Len(pt.Txn.application_args[2]) == pt.Int(8)),
        pt.Assert(pt.Btoi(pt.Txn.application_args[2]) > pt.Global.latest_timestamp()),
        pt.Assert(pt.Txn.sender() != pt.Global.zero_address()),
        grant_existing_consent,
        pt.If(grant_existing_consent.hasValue())
        .Then(pt.App.box_put(box_name, pt.Txn.application_args[2]))
        .Else(
            pt.Seq(
                pt.Assert(pt.App.box_create(box_name, pt.Int(8))),
                pt.App.box_put(box_name, pt.Txn.application_args[2]),
            )
        ),
        pt.Approve(),
    )

    revoke = pt.Seq(
        pt.Assert(pt.Txn.application_args.length() == pt.Int(2)),
        pt.Assert(hospital_arg_valid),
        revoke_existing_consent,
        pt.Assert(revoke_existing_consent.hasValue()),
        pt.Assert(pt.App.box_delete(box_name)),
        pt.Approve(),
    )

    # For check, args are [b"check", patient_address, hospital_address].
    # Anyone may query; the contract only approves if the patient's consent
    # box for the specified hospital exists and has not expired.
    check_box_name = pt.Concat(
        pt.Bytes(CONSENT_PREFIX),
        pt.Txn.application_args[1],
        pt.Txn.application_args[2],
    )
    check_value = pt.App.box_get(check_box_name)

    check = pt.Seq(
        check_value,
        pt.Assert(pt.Txn.application_args.length() == pt.Int(3)),
        pt.Assert(pt.Len(pt.Txn.application_args[1]) == pt.Int(32)),
        pt.Assert(pt.Len(pt.Txn.application_args[2]) == pt.Int(32)),
        pt.Assert(check_value.hasValue()),
        pt.Assert(pt.Btoi(check_value.value()) > pt.Global.latest_timestamp()),
        pt.Approve(),
    )

    dispatch = pt.Seq(
        pt.Assert(pt.Txn.application_args.length() >= pt.Int(1)),
        pt.If(operation == pt.Bytes("grant"))
        .Then(grant)
        .ElseIf(operation == pt.Bytes("revoke"))
        .Then(revoke)
        .ElseIf(operation == pt.Bytes("check"))
        .Then(check)
        .Else(pt.Reject()),
    )

    return pt.Seq(
        pt.Assert(pt.Txn.on_completion() == pt.OnComplete.NoOp),
        pt.If(pt.Txn.application_id() == pt.Int(0))
        .Then(pt.Approve())
        .Else(dispatch),
    )


def clear_state_program():
    """No local state is used by this application."""
    _require_pyteal()
    return pt.Approve()


def compile_programs(output_dir: str | Path = ".") -> tuple[Path, Path]:
    """Compile approval and clear programs to TEAL source files."""
    _require_pyteal()
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    approval_path = output / "patient_consent_approval.teal"
    clear_path = output / "patient_consent_clear.teal"

    approval_teal = pt.compileTeal(
        approval_program(),
        mode=pt.Mode.Application,
        version=AVM_VERSION,
    )
    clear_teal = pt.compileTeal(
        clear_state_program(),
        mode=pt.Mode.Application,
        version=AVM_VERSION,
    )

    approval_path.write_text(approval_teal, encoding="utf-8")
    clear_path.write_text(clear_teal, encoding="utf-8")
    return approval_path, clear_path


if __name__ == "__main__":
    approval_file, clear_file = compile_programs(Path(__file__).parent)
    print(f"Approval program written to: {approval_file}")
    print(f"Clear program written to: {clear_file}")
