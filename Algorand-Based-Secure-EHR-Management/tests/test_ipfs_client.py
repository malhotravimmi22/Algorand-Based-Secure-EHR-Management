"""Unit tests for the bounded IPFS Kubo HTTP client."""
import pytest

from ipfs.ipfs_client import IPFSClient


class FakeResponse:
    content = b"encrypted-payload"

    def raise_for_status(self):
        return None

    def json(self):
        return {"Hash": "Qm12345678901234567890123456789012345678901234"}


def test_ipfs_client_requires_http_api_url():
    with pytest.raises(ValueError, match="HTTP"):
        IPFSClient("file:///tmp/ipfs")


def test_ipfs_client_requires_positive_timeout():
    with pytest.raises(ValueError, match="timeout"):
        IPFSClient("http://127.0.0.1:5001", timeout=0)


def test_ipfs_add_rejects_empty_or_non_bytes_payload():
    client = IPFSClient("http://127.0.0.1:5001")
    with pytest.raises(ValueError, match="non-empty"):
        client.add_bytes(b"")
    with pytest.raises(ValueError, match="non-empty"):
        client.add_bytes("plaintext")


def test_ipfs_get_rejects_path_like_cid():
    client = IPFSClient("http://127.0.0.1:5001")
    with pytest.raises(ValueError, match="CID"):
        client.get_bytes("../etc/passwd")


def test_ipfs_add_and_get_use_bounded_requests(monkeypatch):
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setattr("ipfs.ipfs_client.requests.post", fake_post)
    client = IPFSClient("http://127.0.0.1:5001", timeout=7)
    cid = client.add_bytes(b"ciphertext", filename="../../ignored-name")
    assert cid.startswith("Qm")
    assert calls[0][1]["timeout"] == 7
    assert calls[0][1]["files"]["file"][0] == "encrypted-ehr.bin"

    payload = client.get_bytes(cid)
    assert payload == b"encrypted-payload"
    assert calls[1][1]["params"]["arg"] == cid
    assert calls[1][1]["timeout"] == 7
