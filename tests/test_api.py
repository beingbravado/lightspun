import json

from fastapi.testclient import TestClient

import app as api


client = TestClient(api.app)


def test_top_provider_npis_success_with_dummy_data(monkeypatch):
    dummy_claims = [
        {
            "provider_npi": 111,
            "D0120": {
                "provider_fee": 100,
                "member_fee": 50,
                "allowed_fee": 20,
            },
            "D2140": {
                "provider_fee": 70,
                "member_fee": 10,
                "allowed_fee": 30,
            },
        },
        {
            "provider_npi": 222,
            "D0120": {
                "provider_fee": 20,
                "member_fee": 20,
                "allowed_fee": 10,
            },
        },
        {
            "provider_npi": 111,
            "D3330": {
                "provider_fee": 10,
                "member_fee": 5,
                "allowed_fees": 3,
            },
        },
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 200
    payload = response.json()

    assert payload["count"] == 2
    assert payload["items"][0]["provider_npi"] == "111"
    assert payload["items"][0]["net_fee"] == 192.0
    assert payload["items"][1]["provider_npi"] == "222"
    assert payload["items"][1]["net_fee"] == 30.0


def test_top_provider_npis_missing_provider_npi_returns_400(monkeypatch):
    dummy_claims = [
        {
            "D0120": {
                "provider_fee": 100,
                "member_fee": 50,
                "allowed_fee": 20,
            }
        }
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "provider_npi" in response.json()["detail"]


def test_top_provider_npis_missing_member_fee_returns_400(monkeypatch):
    dummy_claims = [
        {
            "provider_npi": 111,
            "D0120": {
                "provider_fee": 100,
                "allowed_fee": 20,
            },
        }
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "member_fee" in response.json()["detail"]


def test_top_provider_npis_missing_allowed_fee_returns_400(monkeypatch):
    dummy_claims = [
        {
            "provider_npi": 111,
            "D0120": {
                "provider_fee": 100,
                "member_fee": 20,
            },
        }
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "allowed_fee" in response.json()["detail"]


def test_top_provider_npis_malformed_json_returns_400(monkeypatch):
    def _raise_json_error():
        raise json.JSONDecodeError("Expecting value", "", 0)

    monkeypatch.setattr(api, "load_claims_from_file", _raise_json_error)

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "Expecting value" in response.json()["detail"]


def test_top_provider_npis_empty_array_returns_400(monkeypatch):
    monkeypatch.setattr(api, "load_claims_from_file", lambda: [])

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "No valid claims found" in response.json()["detail"]


def test_top_provider_npis_no_valid_event_object_returns_400(monkeypatch):
    dummy_claims = [{"provider_npi": 111}]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 400
    assert "No valid event objects" in response.json()["detail"]


def test_top_provider_npis_non_numeric_fee_values_defaults_to_zero(monkeypatch):
    dummy_claims = [
        {
            "provider_npi": 999,
            "D0120": {
                "provider_fee": "xyz",
                "member_fee": "abc",
                "allowed_fee": "def",
            },
        }
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["items"][0]["provider_npi"] == "999"
    assert payload["items"][0]["net_fee"] == 0.0


def test_top_provider_npis_capitalization_normalization(monkeypatch):
    dummy_claims = [
        {
            "PROVIDER_NPI": 333,
            "D0120": {
                "PROVIDER_FEE": 10,
                "MEMBER_FEE": 5,
                "ALLOWED_FEE": 3,
            },
        }
    ]

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["items"][0]["provider_npi"] == "333"
    assert payload["items"][0]["net_fee"] == 12.0


def test_top_provider_npis_limit_behavior_with_more_than_ten_providers(monkeypatch):
    dummy_claims = []
    for provider_npi in range(1, 13):  # 12 providers
        dummy_claims.append(
            {
                "provider_npi": provider_npi,
                "D0120": {
                    "provider_fee": provider_npi * 10,
                    "member_fee": 0,
                    "allowed_fee": 0,
                },
            }
        )

    monkeypatch.setattr(api, "load_claims_from_file", lambda: dummy_claims)

    response = client.get("/top-provider-npis")

    assert response.status_code == 200
    payload = response.json()

    assert payload["count"] == 10
    assert len(payload["items"]) == 10

    # Sorted descending by net_fee, so provider 12 first, provider 3 last in top 10.
    assert payload["items"][0]["provider_npi"] == "12"
    assert payload["items"][0]["net_fee"] == 120.0
    assert payload["items"][-1]["provider_npi"] == "3"
    assert payload["items"][-1]["net_fee"] == 30.0
