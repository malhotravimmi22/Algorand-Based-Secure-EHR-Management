"""Compile and structurally inspect PyTeal examples for the documented AVM v8 target."""
import pyteal as pt

from smart_contracts.ehr_registry import approval_program as ehr_registry_program
from smart_contracts.ehr_registry import clear_state_program as ehr_registry_clear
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


def test_patient_consent_compiles_to_teal_v8():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)
    clear = pt.compileTeal(consent_clear(), pt.Mode.Application, version=8)
    assert approval.startswith("#pragma version 8")
    assert clear.startswith("#pragma version 8")


def test_patient_consent_uses_box_storage_and_expiry_checks():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)

    # These opcodes prove that the generated TEAL includes the expected
    # box-backed consent operations; they do not replace TestNet execution.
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
