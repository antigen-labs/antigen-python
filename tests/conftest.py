import pytest
import requests


@pytest.fixture(scope="session")
def wiremock_server():
    yield "http://localhost:8089"


@pytest.fixture(scope="session")
def base_url():
    return "http://localhost:8089"


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer 123"}


@pytest.fixture
def api_client(base_url):
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    
    class APIClient:
        def __init__(self, base_url, session):
            self.base_url = base_url
            self.session = session
            
        def get(self, path, headers=None, params=None):
            url = f"{self.base_url}{path}"
            return self.session.get(url, headers=headers, params=params)
            
        def post(self, path, json_data, headers=None):
            url = f"{self.base_url}{path}"
            return self.session.post(url, json=json_data, headers=headers)
            
        def put(self, path, json_data, headers=None):
            url = f"{self.base_url}{path}"
            return self.session.put(url, json=json_data, headers=headers)
            
        def delete(self, path, headers=None):
            url = f"{self.base_url}{path}"
            return self.session.delete(url, headers=headers)
    
    return APIClient(base_url, session)