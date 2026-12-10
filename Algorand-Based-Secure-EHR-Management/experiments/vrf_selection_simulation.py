"""Educational stake-weighted selection simulation; not Algorand's native VRF."""
import hashlib
import hmac
from typing import Iterable

def selection_score(secret: bytes, seed: bytes, participant_id: str) -> int:
    message = seed + b"|" + participant_id.encode("utf-8")
    digest = hmac.new(secret, message, hashlib.sha256).digest()
    return int.from_bytes(digest, "big")

def select_participants(
    stakes: dict[str, int], total_weight: int, seed: bytes, secret: bytes,
    threshold_fraction: float = 0.10
) -> list[str]:
    if total_weight <= 0 or any(weight < 0 for weight in stakes.values()):
        raise ValueError("Stake weights must be non-negative and total weight positive")
    if not 0 < threshold_fraction <= 1:
        raise ValueError("threshold_fraction must be in (0, 1]")
    selected = []
    max_value = 2**256
    for pid, weight in stakes.items():
        if weight == 0:
            continue
        # Illustrative stake-scaled probability, capped at 1.
        probability = min(1.0, threshold_fraction * weight / total_weight * len(stakes))
        if selection_score(secret, seed, pid) < int(probability * max_value):
            selected.append(pid)
    return selected

if __name__ == "__main__":
    stake = {"node-A": 40, "node-B": 30, "node-C": 20, "node-D": 10}
    print(select_participants(stake, sum(stake.values()), b"experiment-seed",
                              b"replace-with-experiment-secret"))
