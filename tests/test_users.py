import pytest
import re
from typing import Any, Dict


class TestUsers:

    def test_get_users(self, wiremock_server, api_client, auth_headers):
        params = {
            "page": 1,
            "limit": 50,
            "role": "user"
        }

        response = api_client.get("/api/v1/users", headers=auth_headers, params=params)

        assert response.status_code == 200
        json_data = response.json()
        assert len(json_data["data"]) > 0
        assert len(json_data["data"]) == 3
        assert json_data["pagination"]["total"] > 0

    def test_get_user(self, wiremock_server, api_client):
        user_id = 1001
        
        response = api_client.get(f"/api/v1/users/{user_id}")

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["id"] == user_id
        assert json_data["username"] is not None
        assert json_data["email"] is not None
        assert json_data["profile"]["firstName"] is not None
        assert json_data["profile"]["lastName"] is not None

    def test_user_subscription_data(self, wiremock_server, api_client):
        user_id = 1001
        
        response = api_client.get(f"/api/v1/users/{user_id}")

        json_data = response.json()
        assert json_data["subscription"]["plan"] == "premium"
        assert json_data["subscription"]["status"] == "active"
        assert json_data["subscription"]["expiresAt"] is not None
        assert len(json_data["subscription"]["features"]) > 0

        features = json_data["subscription"]["features"]
        assert "advanced_analytics" in features

    def test_user_preferences_with_null_values(self, wiremock_server, api_client):
        user_id = 1001
        
        response = api_client.get(f"/api/v1/users/{user_id}")

        json_data = response.json()
        assert json_data["preferences"]["notifications"]["email"] is True
        assert json_data["preferences"]["notifications"]["push"] is False

        sms_notification = json_data["preferences"]["notifications"]["sms"]
        assert sms_notification is None

        assert json_data["preferences"]["theme"] == "dark"
        assert json_data["preferences"]["language"] == "en"

    def test_user_metadata(self, wiremock_server, api_client):
        user_id = 1001
        
        response = api_client.get(f"/api/v1/users/{user_id}")

        json_data = response.json()
        assert json_data["metadata"]["createdAt"] is not None
        assert json_data["metadata"]["lastLoginAt"] is not None
        assert json_data["metadata"]["loginCount"] > 0
        assert json_data["metadata"]["isVerified"] is True

        created_at = json_data["metadata"]["createdAt"]
        iso_pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
        assert re.match(iso_pattern, created_at), "Timestamp should match ISO format"

    def test_users_list_filtering(self, wiremock_server, api_client, auth_headers):
        params = {
            "page": 1,
            "limit": 50,
            "role": "admin"
        }

        response = api_client.get("/api/v1/users", headers=auth_headers, params=params)

        assert response.status_code == 200
        json_data = response.json()
        assert len(json_data["data"]) > 0

        user_roles = [user["role"] for user in json_data["data"]]
        assert "admin" in user_roles, "Should have at least one admin user"