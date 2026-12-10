"""Minimal IPFS Kubo HTTP API client."""
import requests

class IPFSClient:
    def __init__(self, api_url: str, timeout: int = 60):
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

    def add_bytes(self, data: bytes, filename: str = "encrypted-ehr.bin") -> str:
        response = requests.post(
            f"{self.api_url}/api/v0/add",
            files={"file": (filename, data, "application/octet-stream")},
            params={"pin": "true"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        result = response.json()
        cid = result.get("Hash")
        if not cid:
            raise RuntimeError("IPFS response did not contain a CID")
        return cid

    def get_bytes(self, cid: str) -> bytes:
        response = requests.post(
            f"{self.api_url}/api/v0/cat",
            params={"arg": cid},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.content
