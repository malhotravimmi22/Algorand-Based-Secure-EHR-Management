"""Parameterized PostgreSQL repositories for patient and hospital metadata."""
from __future__ import annotations

from typing import Any, Optional

import psycopg2

from database.connection import get_connection


def create_patient_record(
    *, patient_id: str, email: str, display_name: Optional[str],
    password_salt: str, password_hash: str, consent_status: str = "not_granted"
) -> dict[str, Any]:
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO patients
                       (patient_id, email, display_name, password_salt_hex,
                        password_hash_hex, consent_status)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       RETURNING patient_id, email, display_name, consent_status""",
                    (patient_id, email, display_name, password_salt, password_hash, consent_status),
                )
                row = cursor.fetchone()
        return {"patient_id": row[0], "email": row[1], "display_name": row[2], "consent_status": row[3]}
    except psycopg2.IntegrityError as exc:
        raise ValueError("A patient account with this email already exists.") from exc


def get_patient_by_email(email: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT patient_id, email, display_name, password_salt_hex,
                          password_hash_hex, consent_status
                   FROM patients WHERE email = %s""",
                (email,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "patient_id": row[0], "email": row[1], "display_name": row[2],
        "password_salt": row[3], "password_hash": row[4], "consent_status": row[5],
    }


def create_hospital_record(
    *, hospital_id: str, hospital_name: str, registration_number: str,
    email: str, address: str, password_salt: str, password_hash: str,
    verification_status: str = "pending"
) -> dict[str, Any]:
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO hospitals
                       (hospital_id, hospital_name, registration_number, email, address,
                        password_salt_hex, password_hash_hex, verification_status)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                       RETURNING hospital_id, hospital_name, registration_number, email,
                                 address, verification_status""",
                    (hospital_id, hospital_name, registration_number, email, address,
                     password_salt, password_hash, verification_status),
                )
                row = cursor.fetchone()
        return {
            "hospital_id": row[0], "hospital_name": row[1],
            "registration_number": row[2], "email": row[3],
            "address": row[4], "verification_status": row[5],
        }
    except psycopg2.IntegrityError as exc:
        raise ValueError("Hospital email or registration number is already registered.") from exc


def get_hospital_by_email(email: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT hospital_id, hospital_name, registration_number, email, address,
                          password_salt_hex, password_hash_hex, verification_status
                   FROM hospitals WHERE email = %s""",
                (email,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "hospital_id": row[0], "hospital_name": row[1],
        "registration_number": row[2], "email": row[3], "address": row[4],
        "password_salt": row[5], "password_hash": row[6],
        "verification_status": row[7],
    }


def get_hospital_by_id(hospital_id: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """SELECT hospital_id, hospital_name, registration_number, email, address,
                          password_salt_hex, password_hash_hex, verification_status
                   FROM hospitals WHERE hospital_id = %s""",
                (hospital_id,),
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "hospital_id": row[0], "hospital_name": row[1],
        "registration_number": row[2], "email": row[3], "address": row[4],
        "password_salt": row[5], "password_hash": row[6],
        "verification_status": row[7],
    }


def set_hospital_verification_status(hospital_id: str, status: str) -> bool:
    """Administrative helper; callers must enforce trusted authorization."""
    if status not in {"pending", "verified", "rejected", "suspended"}:
        raise ValueError("Unsupported hospital verification status.")
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE hospitals SET verification_status = %s WHERE hospital_id = %s",
                (status, hospital_id),
            )
            return cursor.rowcount == 1
