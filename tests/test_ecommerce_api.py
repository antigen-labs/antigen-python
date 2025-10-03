import pytest
import jsonpath_ng as jp


class TestECommerceAPI:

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

        assert response.status_code == 201
        json_data = response.json()
        assert json_data["id"] is not None
        assert json_data["status"] == "pending"
        assert json_data["amount"] == 2500
        assert json_data["currency"] == "usd"
        assert json_data["customer"]["email"] is not None
        assert json_data["paymentMethod"]["card"]["last4"] is not None

    def test_get_payment_details(self, wiremock_server, api_client, auth_headers):
        payment_id = "pay_1Nz3Q82eZvKYlo2C9EbE7PKr"

        response = api_client.get(f"/api/v1/payments/{payment_id}", headers=auth_headers)

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["id"] == payment_id
        assert json_data["status"] == "succeeded"
        assert json_data["amount"] == 2500

        assert json_data["customer"]["name"] is not None
        assert json_data["billing"]["address"]["city"] is not None
        assert json_data["paymentMethod"]["card"]["brand"] == "visa"

        assert json_data["refunds"]["total"] == 0
        assert len(json_data["refunds"]["data"]) == 0

    def test_create_order(self, wiremock_server, api_client, auth_headers):
        request_body = {
            "customerId": "cus_N4qFJ3gTQd8fR2",
            "items": [
                {
                    "productId": "prod_laptop_stand",
                    "quantity": 1
                }
            ],
            "shipping": {
                "address": {
                    "line1": "456 Oak Avenue",
                    "city": "Portland",
                    "state": "OR",
                    "postalCode": "97201",
                    "country": "US"
                }
            }
        }

        response = api_client.post("/api/v1/orders", request_body, headers=auth_headers)

        assert response.status_code == 201
        json_data = response.json()
        assert json_data["id"] is not None
        assert json_data["status"] == "pending"
        assert json_data["customer"]["email"] is not None
        assert json_data["totals"]["total"] > 0
        assert len(json_data["items"]) > 0

    def test_get_orders_list(self, wiremock_server, api_client, auth_headers):
        params = {
            "limit": 50,
            "offset": 0
        }

        response = api_client.get("/api/v1/orders", headers=auth_headers, params=params)

        assert response.status_code == 200
        json_data = response.json()
        assert len(json_data["data"]) > 0
        assert json_data["pagination"]["limit"] == 50
        assert json_data["pagination"]["offset"] == 0
        assert json_data["pagination"]["total"] > 0

        first_order = json_data["data"][0]
        assert first_order["id"] is not None
        assert first_order["customer"]["email"] is not None
        assert len(first_order["items"]) > 0

    def test_get_product_details(self, wiremock_server, api_client):
        product_id = "prod_wireless_headphones"

        response = api_client.get(f"/api/v1/products/{product_id}")

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["id"] == product_id
        assert json_data["name"] is not None
        assert json_data["price"]["amount"] > 0
        assert json_data["price"]["currency"] == "usd"

        assert json_data["inventory"]["quantity"] >= 0
        assert json_data["specifications"]["brand"] is not None
        assert len(json_data["specifications"]["features"]) > 0
        assert json_data["ratings"]["average"] > 0

        is_featured = json_data["metadata"]["isFeatured"]
        assert is_featured is not None

    def test_get_user_details(self, wiremock_server, api_client):
        user_id = 1001

        response = api_client.get(f"/api/v1/users/{user_id}")

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["id"] == user_id
        assert json_data["username"] is not None
        assert json_data["email"] is not None

        assert json_data["profile"]["firstName"] is not None
        assert json_data["profile"]["lastName"] is not None

        assert len(json_data["subscription"]["features"]) > 0
        assert json_data["metadata"]["loginCount"] > 0

    def test_get_users_list(self, wiremock_server, api_client, auth_headers):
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

        assert json_data["pagination"]["page"] == 1
        assert json_data["pagination"]["limit"] == 50
        assert json_data["pagination"]["total"] > 0

        first_user_role = json_data["data"][0]["role"]
        assert first_user_role in ["user", "admin", "moderator"]

        third_user_avatar = json_data["data"][2]["profile"]["avatar"]
        assert third_user_avatar is None