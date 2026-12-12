
import os
import requests
from dotenv import load_dotenv

load_dotenv()


class ERPClient:

    def __init__(self):
        self.base_url = os.getenv(
            "ERP_BASE_URL",
            "http://localhost:8080"
        ).rstrip("/")

        self.email = os.getenv("ERP_EMAIL")
        self.password = os.getenv("ERP_PASSWORD")
        self.session = requests.Session()

    def login(self):
        if not self.email or not self.password:
            raise ValueError("ERP credentials are missing")

        response = self.session.post(
            f"{self.base_url}/api/v1/auth/login",
            json={
                "email": self.email,
                "password": self.password
            },
            timeout=10
        )

        response.raise_for_status()
        data = response.json()

        self.session.headers.update({
            "Authorization": f"Bearer {data['accessToken']}"
        })

        return data["user"]

    def _get(self, endpoint, params=None):
        response = self.session.get(
            f"{self.base_url}{endpoint}",
            params=params,
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    def get_businesses(self):
        return self._get("/api/v1/businesses")

    def list_inventory(self, business_id, page=0, size=20):
        return self._get(
            f"/api/v1/businesses/{business_id}/inventory",
            params={"page": page, "size": size}
        )

    def get_inventory(self, business_id, inventory_id):
        return self._get(
            f"/api/v1/businesses/{business_id}"
            f"/inventory/{inventory_id}"
        )

    def get_consumption(
        self,
        business_id,
        inventory_id,
        start_date,
        end_date
    ):
        return self._get(
            f"/api/v1/businesses/{business_id}"
            f"/reports/consumption/{inventory_id}",
            params={
                "from": start_date,
                "to": end_date
            }
        )
