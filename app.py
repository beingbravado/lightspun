from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Top Provider NPI API")

DATA_FILE = Path(__file__).parent / "data.json"


def _lowercase_keys(value: Any) -> Any:
    """Recursively convert all dictionary keys to lowercase."""
    if isinstance(value, dict):
        return {str(k).lower(): _lowercase_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_lowercase_keys(item) for item in value]
    return value


def _to_number(value: Any) -> float:
    """Convert numeric-like values to float; use 0 for invalid values."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return 0.0
    return 0.0


def preprocess_claims(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Pre-processing:
    1) convert all keys to lowercase
    2) add a unique UUID field `id` for each claim object
    """
    normalized = _lowercase_keys(claims)
    processed: list[dict[str, Any]] = []

    for claim in normalized:
        if not isinstance(claim, dict):
            continue
        claim_copy = dict(claim)
        claim_copy["id"] = str(uuid.uuid4())
        processed.append(claim_copy)

    return processed


def validate_claims_or_raise(claims: list[dict[str, Any]]) -> None:
    """Validate required fields for each claim and each event in a claim."""
    if not claims:
        raise ValueError("No valid claims found in payload")

    for claim_index, claim in enumerate(claims):
        if "provider_npi" not in claim:
            raise ValueError(
                f"Missing required field 'provider_npi' in claim at index {claim_index}"
            )

        event_keys = [
            key
            for key, value in claim.items()
            if key not in {"provider_npi", "id"} and isinstance(value, dict)
        ]

        if not event_keys:
            raise ValueError(
                f"No valid event objects found for claim at index {claim_index}"
            )

        for event_key in event_keys:
            event = claim[event_key]

            if "provider_fee" not in event:
                raise ValueError(
                    "Missing required field 'provider_fee' "
                    f"in event '{event_key}' for claim at index {claim_index}"
                )

            if "member_fee" not in event:
                raise ValueError(
                    "Missing required field 'member_fee' "
                    f"in event '{event_key}' for claim at index {claim_index}"
                )

            if "allowed_fee" not in event and "allowed_fees" not in event:
                raise ValueError(
                    "Missing required field 'allowed_fee' (or 'allowed_fees') "
                    f"in event '{event_key}' for claim at index {claim_index}"
                )


def _claim_net_fee(claim: dict[str, Any]) -> float:
    """
    Net fee per event: provider_fee + member_fee - allowed_fee
    Claim net fee is sum of net fees across all event codes (e.g. d0120, d2140).
    """
    total = 0.0

    for key, value in claim.items():
        if key in {"provider_npi", "id"}:
            continue
        if not isinstance(value, dict):
            continue

        provider_fee = _to_number(value.get("provider_fee", 0))
        member_fee = _to_number(value.get("member_fee", 0))

        # Handle both allowed_fee and allowed_fees spellings
        allowed_fee = _to_number(
            value.get("allowed_fee", value.get("allowed_fees", 0))
        )

        total += provider_fee + member_fee - allowed_fee

    return total


def top_provider_npis(claims: list[dict[str, Any]], limit: int = 10) -> list[dict[str, Any]]:
    """
    Build hashmap: provider_npi -> aggregated net_fee.
    Return top `limit` providers by max net_fee.
    """
    provider_totals: dict[str, float] = {}

    for claim in claims:
        provider_npi = claim.get("provider_npi")
        if provider_npi is None:
            continue

        provider_key = str(provider_npi)
        provider_totals[provider_key] = provider_totals.get(provider_key, 0.0) + _claim_net_fee(
            claim
        )

    sorted_items = sorted(provider_totals.items(), key=lambda item: item[1], reverse=True)

    return [
        {"provider_npi": provider_npi, "net_fee": round(net_fee, 2)}
        for provider_npi, net_fee in sorted_items[:limit]
    ]


def load_claims_from_file(file_path: Path = DATA_FILE) -> list[dict[str, Any]]:
    if not file_path.exists():
        raise FileNotFoundError(f"data file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    if not isinstance(payload, list):
        raise ValueError("Expected top-level JSON array in data.json")

    return payload


@app.get("/top-provider-npis")
def get_top_provider_npis() -> dict[str, Any]:
    """
    GET API to return top 10 provider_npis with maximum net_fee.
    """
    try:
        raw_claims = load_claims_from_file()
        processed_claims = preprocess_claims(raw_claims)
        validate_claims_or_raise(processed_claims)
        result = top_provider_npis(processed_claims, limit=10)
        return {"count": len(result), "items": result}
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
