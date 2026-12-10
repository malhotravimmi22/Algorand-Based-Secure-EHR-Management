"""Minimal, bounded IPFS Kubo HTTP API client for encrypted EHR payloads."""
from __future__ import annotations

import re

import requests


_CID_PATTERN = re.compile(r"^[A-Za-z0-9]{10,128}$")


def _validate_cid(cid: str) -> str:
    """Reject empty, path-like, whitespace, or unexpectedly long CID input."""
    if not isinstance(cid, str) or not _CID_PATTERN.fullmatch(cid):
        raise ValueError("A valid-looking IPFS CID (10–128 alphanumeric characters) is required.")
    return cid


class IPFSClient:
    def __init__(self, api_url: str, timeout: int = 60):
        if not isinstance(api_url, str) or not api_url.startswith(("http://", "https://")):
            raise ValueError("IPFS_API_URL must be an HTTP(S) Kubo API URL.")
        if not isinstance(timeout, int) or timeout <= 0:
            raise ValueError("IPFS request timeout must be a positive integer.")
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

    def add_bytes(self, data: bytes, filename: str = "encrypted-ehr.bin") -> str:
        if not isinstance(data, bytes) or not data:
            raise ValueError("Only non-empty encrypted bytes can be uploaded to IPFS.")
        response = requests.post(
            f"{self.api_url}/api/v0/add",
            files={"file": ("encrypted-ehr.bin", data, "application/octet-stream")},
            params={"pin": "true"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        result = response.json()
        cid = result.get("Hash") if isinstance(result, dict) else None
        return _validate_cid(cid)

    def get_bytes(self, cid: str) -> bytes:
        safe_cid = _validate_cid(cid)
        response = requests.post(
            f"{self.api_url}/api/v0/cat",
            params={"arg": safe_cid},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.content
