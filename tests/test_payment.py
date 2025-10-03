import pytest
import re


class TestPayment:

    def test_create_payment(self, wiremock_server, api_client, auth_headers):
        request_body = {
            "amount": 2500,
            "currency": "usd", 
            "orderId": "order_456789",
            "paymentMethod": {
                "type": "card",
                "cardId": "pm_1Nz3Q72eZvKYlo2CvJEwRG4c"
            }
        }

        response = api_client.post("/api/v1/payments", request_body, headers=auth_headers)

        assert response.status_code == 201, "Check status code"
        json_data = response.json()
        assert json_data["id"] is not None, "check payment id field"
        assert json_data["status"] == "pending", "check status field"
        assert json_data["amount"] == 2500, "check amount field"
        assert json_data["currency"] == "usd", "check currency field"

    def test_get_payment(self, wiremock_server, api_client, auth_headers):
        payment_id = "pay_1Nz3Q82eZvKYlo2C9EbE7PKr"

        response = api_client.get(f"/api/v1/payments/{payment_id}", headers=auth_headers)

        assert response.status_code == 200, "Check status code"
        json_data = response.json()
        assert json_data["id"] == payment_id, "check payment id field"
        assert json_data["status"] == "succeeded", "check status field"
        assert json_data["amount"] == 2500, "check amount field"
        assert json_data["customer"]["email"] is not None, "check customer email"
        assert json_data["paymentMethod"]["card"]["last4"] is not None, "check card last4"

    def test_payment_method_validation(self, wiremock_server, api_client, auth_headers):
        payment_id = "pay_1Nz3Q82eZvKYlo2C9EbE7PKr"

        response = api_client.get(f"/api/v1/payments/{payment_id}", headers=auth_headers)

        json_data = response.json()
        assert json_data["paymentMethod"]["type"] == "card"
        assert json_data["paymentMethod"]["card"]["brand"] == "visa"
        assert json_data["paymentMethod"]["card"]["last4"] == "4242"
        assert json_data["paymentMethod"]["card"]["expiryMonth"] == 12
        assert json_data["paymentMethod"]["card"]["expiryYear"] == 2025
        assert json_data["paymentMethod"]["card"]["country"] == "US"

    def test_payment_timestamps(self, wiremock_server, api_client, auth_headers):
        payment_id = "pay_1Nz3Q82eZvKYlo2C9EbE7PKr"

        response = api_client.get(f"/api/v1/payments/{payment_id}", headers=auth_headers)

        json_data = response.json()
        assert json_data["timestamps"]["createdAt"] is not None
        assert json_data["timestamps"]["updatedAt"] is not None
        assert json_data["timestamps"]["succeededAt"] is not None

        created_at = json_data["timestamps"]["createdAt"]
        iso_pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
        assert re.match(iso_pattern, created_at), "Timestamp should match ISO format"

    def test_payment_refunds_array(self, wiremock_server, api_client, auth_headers):
        payment_id = "pay_1Nz3Q82eZvKYlo2C9EbE7PKr"

        response = api_client.get(f"/api/v1/payments/{payment_id}", headers=auth_headers)

        json_data = response.json()
        assert json_data["refunds"]["total"] == 0
        assert len(json_data["refunds"]["data"]) == 0