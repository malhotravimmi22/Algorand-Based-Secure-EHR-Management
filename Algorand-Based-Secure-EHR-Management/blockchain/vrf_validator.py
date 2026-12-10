"""
Stake-weighted validator-selection simulation for an Algorand-based EHR study.

File:
    blockchain/vrf_validator.py

Purpose:
    - Simulate stake-weighted committee selection.
    - Demonstrate deterministic, seed-based VRF-like eligibility proofs.
    - Compare the simulation with a simple conventional PoS selection baseline.
    - Report selection counts, stake share, selection share, and fairness metrics.

IMPORTANT RESEARCH SCOPE:
    This is an educational simulation, NOT Algorand's production consensus
    implementation and NOT a cryptographic VRF implementation. HMAC-SHA256 is
    used as a deterministic stand-in so reviewers can reproduce the experiment.
    Algorand uses protocol-specific cryptographic sortition and VRF mechanisms.
    Do not describe this file as implementing the actual Algorand protocol.

The simulation models binomial sortition:
    p = committee_size / total_stake_units
    selected_units_i ~ Binomial(stake_units_i, p)

A validator is eligible when at least one of its stake units is selected.
The HMAC-derived values are deterministic for a given secret, seed, validator,
and stake-unit index.

Run without installing third-party packages:
    python blockchain/vrf_validator.py

Optional:
    python blockchain/vrf_validator.py --rounds 500 --committee-size 20 --seed research-demo

No patient data, private keys, or blockchain credentials are used.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import secrets
from dataclasses import asdict, dataclass
from typing import Dict, Iterable, List, Sequence, Tuple


@dataclass(frozen=True)
class Validator:
    """A simulated validator with a public label and positive stake units."""

    validator_id: str
    stake_units: int


DEFAULT_VALIDATORS: Tuple[Validator, ...] = (
    Validator("Validator-A", 40),
    Validator("Validator-B", 25),
    Validator("Validator-C", 20),
    Validator("Validator-D", 10),
    Validator("Validator-E", 5),
)


def _validate_validators(validators: Sequence[Validator]) -> int:
    if not validators:
        raise ValueError("At least one validator is required.")

    seen = set()
    total = 0
    for validator in validators:
        if not validator.validator_id:
            raise ValueError("Validator IDs must not be empty.")
        if validator.validator_id in seen:
            raise ValueError(f"Duplicate validator ID: {validator.validator_id}")
        if not isinstance(validator.stake_units, int) or validator.stake_units <= 0:
            raise ValueError("Each validator must have a positive integer stake.")
        seen.add(validator.validator_id)
        total += validator.stake_units
    return total


def _hmac_uniform(secret_key: bytes, message: bytes) -> float:
    """Map an HMAC-SHA256 digest to a reproducible number in [0, 1)."""
    digest = hmac.new(secret_key, message, hashlib.sha256).digest()
    integer = int.from_bytes(digest[:8], byteorder="big", signed=False)
    return integer / 2**64


def vrf_like_sortition(
    validator: Validator,
    *,
    seed: str,
    secret_key: bytes,
    total_stake: int,
    committee_size: int,
) -> Dict[str, object]:
    """
    Simulate stake-proportional binomial sortition for one validator.

    The returned proof is a SHA-256 digest for demonstration and auditability.
    It is not a zero-knowledge proof or an Algorand VRF proof.
    """
    if committee_size <= 0:
        raise ValueError("committee_size must be positive.")
    if total_stake <= 0:
        raise ValueError("total_stake must be positive.")

    probability = min(1.0, committee_size / total_stake)
    selected_units = 0
    proof_material = []

    for unit_index in range(validator.stake_units):
        message = (
            f"{seed}|{validator.validator_id}|{unit_index}".encode("utf-8")
        )
        value = _hmac_uniform(secret_key, message)
        proof_material.append(value.hex() if isinstance(value, bytes) else f"{value:.17g}")
        if value < probability:
            selected_units += 1

    proof = hashlib.sha256(
        "|".join(proof_material).encode("utf-8")
    ).hexdigest()

    return {
        "validator_id": validator.validator_id,
        "stake_units": validator.stake_units,
        "selection_probability_per_unit": probability,
        "selected_subusers": selected_units,
        "eligible": selected_units > 0,
        "proof_digest_demo_only": proof,
    }


def run_vrf_like_round(
    validators: Sequence[Validator],
    *,
    seed: str,
    secret_key: bytes,
    committee_size: int,
) -> List[Dict[str, object]]:
    """Run one deterministic, stake-weighted sortition round."""
    total_stake = _validate_validators(validators)
    return [
        vrf_like_sortition(
            validator,
            seed=seed,
            secret_key=secret_key,
            total_stake=total_stake,
            committee_size=committee_size,
        )
        for validator in validators
    ]


def run_conventional_pos_round(
    validators: Sequence[Validator],
    *,
    seed: str,
    committee_size: int,
) -> List[str]:
    """
    Simple weighted-without-replacement PoS baseline.

    This baseline uses a reproducible hash ranking weighted by stake. It is a
    comparison model only, not a claim about every conventional PoS protocol.
    """
    _validate_validators(validators)
    ranked = []
    for validator in validators:
        digest = hashlib.sha256(
            f"{seed}|{validator.validator_id}".encode("utf-8")
        ).digest()
        uniform = (int.from_bytes(digest[:8], "big") + 1) / (2**64 + 1)
        # Exponential-race key: higher stake tends to receive a smaller key.
        weighted_key = -math.log(uniform) / validator.stake_units
        ranked.append((weighted_key, validator.validator_id))

    ranked.sort()
    count = min(max(1, committee_size), len(validators))
    return [validator_id for _, validator_id in ranked[:count]]


def _gini(values: Iterable[float]) -> float:
    """Calculate the Gini coefficient; 0 means equal distribution."""
    items = [max(0.0, float(value)) for value in values]
    if not items or sum(items) == 0:
        return 0.0
    items.sort()
    n = len(items)
    weighted_sum = sum((index + 1) * value for index, value in enumerate(items))
    return (2 * weighted_sum) / (n * sum(items)) - (n + 1) / n


def run_experiment(
    validators: Sequence[Validator] = DEFAULT_VALIDATORS,
    *,
    rounds: int = 200,
    committee_size: int = 10,
    seed: str = "algorand-ehr-research",
) -> Dict[str, object]:
    """
    Run repeated VRF-like and baseline rounds and return summary metrics.

    The simulation key is derived from the supplied seed for reproducibility.
    For a real VRF, each validator would use its own protected secret key.
    """
    total_stake = _validate_validators(validators)
    if rounds <= 0:
        raise ValueError("rounds must be positive.")
    if committee_size <= 0:
        raise ValueError("committee_size must be positive.")

    simulation_key = hashlib.sha256(
        f"DEMO-ONLY|{seed}".encode("utf-8")
    ).digest()

    vrf_eligible_counts = {v.validator_id: 0 for v in validators}
    vrf_selected_unit_counts = {v.validator_id: 0 for v in validators}
    pos_selected_counts = {v.validator_id: 0 for v in validators}
    total_vrf_eligible = 0
    total_pos_selected = 0

    for round_index in range(rounds):
        round_seed = f"{seed}|round|{round_index}"

        vrf_results = run_vrf_like_round(
            validators,
            seed=round_seed,
            secret_key=simulation_key,
            committee_size=committee_size,
        )
        for result in vrf_results:
            validator_id = str(result["validator_id"])
            if result["eligible"]:
                vrf_eligible_counts[validator_id] += 1
                total_vrf_eligible += 1
            vrf_selected_unit_counts[validator_id] += int(
                result["selected_subusers"]
            )

        pos_winners = run_conventional_pos_round(
            validators,
            seed=round_seed,
            committee_size=committee_size,
        )
        for validator_id in pos_winners:
            pos_selected_counts[validator_id] += 1
            total_pos_selected += 1

    rows = []
    for validator in validators:
        stake_share = validator.stake_units / total_stake
        rows.append(
            {
                "validator_id": validator.validator_id,
                "stake_units": validator.stake_units,
                "stake_share_percent": round(stake_share * 100, 2),
                "vrf_like_eligible_rounds": vrf_eligible_counts[validator.validator_id],
                "vrf_like_eligibility_rate_percent": round(
                    100 * vrf_eligible_counts[validator.validator_id] / rounds, 2
                ),
                "vrf_like_selected_subusers": vrf_selected_unit_counts[
                    validator.validator_id
                ],
                "pos_baseline_selected_rounds": pos_selected_counts[
                    validator.validator_id
                ],
                "pos_baseline_selection_rate_percent": round(
                    100 * pos_selected_counts[validator.validator_id] / rounds, 2
                ),
            }
        )

    vrf_gini = _gini(vrf_selected_unit_counts.values())
    pos_gini = _gini(pos_selected_counts.values())

    return {
        "experiment": {
            "rounds": rounds,
            "committee_size_parameter": committee_size,
            "total_stake_units": total_stake,
            "seed": seed,
            "method": "HMAC-SHA256 deterministic VRF-like binomial simulation",
            "warning": (
                "Educational simulation only; not Algorand's production VRF, "
                "cryptographic sortition, or consensus implementation."
            ),
        },
        "aggregate": {
            "vrf_like_eligible_validator_rounds": total_vrf_eligible,
            "pos_baseline_validator_selections": total_pos_selected,
            "vrf_like_selected_unit_gini": round(vrf_gini, 4),
            "pos_baseline_selection_gini": round(pos_gini, 4),
        },
        "validator_results": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproducible stake-weighted VRF-like validator simulation."
    )
    parser.add_argument("--rounds", type=int, default=200)
    parser.add_argument("--committee-size", type=int, default=10)
    parser.add_argument("--seed", default="algorand-ehr-research")
    parser.add_argument(
        "--random-seed",
        action="store_true",
        help="Use a fresh random seed; output will not be reproducible.",
    )
    args = parser.parse_args()

    experiment_seed = (
        secrets.token_hex(16) if args.random_seed else args.seed
    )
    result = run_experiment(
        rounds=args.rounds,
        committee_size=args.committee_size,
        seed=experiment_seed,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
