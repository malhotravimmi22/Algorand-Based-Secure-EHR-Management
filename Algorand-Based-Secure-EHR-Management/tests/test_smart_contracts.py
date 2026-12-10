"""Compile the PyTeal research examples against the documented AVM v8 target."""
import pyteal as pt

from smart_contracts.ehr_registry import approval_program as ehr_registry_program
from smart_contracts.ehr_registry import clear_state_program as ehr_registry_clear
from smart_contracts.patient_consent import approval_program as consent_program
from smart_contracts.patient_consent import clear_state_program as consent_clear


def test_ehr_registry_compiles_to_teal_v8():
    approval = pt.compileTeal(ehr_registry_program(), pt.Mode.Application, version=8)
    clear = pt.compileTeal(ehr_registry_clear(), pt.Mode.Application, version=8)
    assert approval.startswith("#pragma version 8")
    assert clear.startswith("#pragma version 8")


def test_patient_consent_compiles_to_teal_v8():
    approval = pt.compileTeal(consent_program(), pt.Mode.Application, version=8)
    clear = pt.compileTeal(consent_clear(), pt.Mode.Application, version=8)
    assert approval.startswith("#pragma version 8")
    assert clear.startswith("#pragma version 8")
