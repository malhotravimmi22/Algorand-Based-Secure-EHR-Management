"""Compile and structurally inspect PyTeal examples for the documented AVM v8 target."""
import pytest
import pyteal as pt

from smart_contracts.ehr_registry import (
    approval_program as ehr_registry_program,
    clear_state_program as ehr_registry_clear,
    record_box_name,
)
from smart_contracts.patient_consent import (
    approval_program as consent_program,
    clear_state_program as consent_clear,
)


def test_ehr_registry_compiles_to_teal_v8():
    approval = pt.compileTeal(ehr_registry_program(), pt.Mode.Application, version=8)
    clear = pt.compileTeal(ehr_registry_clear(), pt.Mode.Application, version=8)
    assert approval.startswith("#pragma version 8")
    assert clear.startswith("#pragma version 8")
    assert "app_global_put" in approval
    assert "box_get" in approval
    assert "box_put" in approval
    assert "box_create" in approval


def test_ehr_registry_supports_multiple_opaque_record_keys():
    first = record_box_name(b"\x01" * 32)
    second = record_box_name(b"\x02" * 32)
    assert first == b"ehr:" + b"\x01" * 32
    assert len(first) == 36
    assert first != second


def test_ehr_registry_rejects_non_32_byte_record_keys():
    with pytest.raises(ValueError, match="32 bytes"):
        record_box_name(b"short")


def test_ehr_registry_dispatches_admin_set_and_digest_and_cid_verify():
    approval = pt.compileTeal(ehr_registry_program(), pt.Mode.Application, version=8)
    assert "set" in approval
    assert "verify" in approval
    assert "box_del" not in approval
    # Verification compares the complete stored value (digest || CID).
    assert "concat" in approval


def test_patient_consent_compiles_to_teal_v8():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)
    clear = pt.compileTeal(consent_clear(), pt.Mode.Application, version=8)
    assert approval.startswith("#pragma version 8")
    assert clear.startswith("#pragma version 8")


def test_patient_consent_uses_box_storage_and_expiry_checks():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)
    assert "box_get" in approval
    assert "box_put" in approval
    assert "box_create" in approval
    assert "box_del" in approval
    assert "global LatestTimestamp" in approval


def test_patient_consent_dispatches_grant_revoke_and_check():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)
    assert "grant" in approval
    assert "revoke" in approval
    assert "check" in approval
