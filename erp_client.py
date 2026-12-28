
import os
import requests
from dotenv import load_dotenv

load_dotenv()


class ERPClient:

    def __init__(self, token: str):

        if not token or not token.strip():
            raise ValueError("JWT token is required")

        self.base_url = os.getenv(
            "ERP_BASE_URL",
            "http://localhost:8080"
        ).rstrip("/")
        self.timeout = float(
             os.getenv("ERP_TIMEOUT", "90")
        )

        self.session = requests.Session()

        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        })

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _get(self, endpoint, params=None):

        response = self.session.get(
            f"{self.base_url}{endpoint}",
            params=params,
            timeout=self.timeout,
            allow_redirects=False
        )

        response.raise_for_status()

        if response.status_code != 200:
            raise requests.HTTPError(
                "Unexpected ERP response",
                response=response
            )

        return response.json()

    def get_businesses(self):
        return self._get("/api/v1/businesses")

    def get_business(self, business_id):
        return self._get(
            f"/api/v1/businesses/{business_id}"
        )

    def list_inventory(
        self,
        business_id,
        page=0,
        size=20
    ):
        return self._get(
            f"/api/v1/businesses/{business_id}/inventory",
            params={
                "page": page,
                "size": size
            }
        )

    def get_inventory(
        self,
        business_id,
        inventory_id
    ):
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
