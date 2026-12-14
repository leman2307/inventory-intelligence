# Frontend Integration Guide — V3

## 1. Base URL

Local development:

```text
http://localhost:8000
```

Android emulator:

```text
http://10.0.2.2:8000
```

Physical devices require the host computer's LAN address and an appropriately exposed API port on a trusted development network.

The default Docker configuration binds the API to localhost only. LAN access requires additional configuration.

## 2. Authentication

Use the same JWT access token received from the Java ERP login endpoint.

```http
Authorization: Bearer <accessToken>
```

No separate AI service login or API key is required.

The Python service forwards the JWT to the Java ERP backend for authorization.

## 3. Intelligence Endpoint

```http
GET /businesses/{businessId}/items/{inventoryId}/intelligence
```

### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| businessId | integer | ERP business ID |
| inventoryId | integer | ERP inventory ID |

Use the inventory ID, not the product ID.

### Query Parameters

| Parameter | Default | Range |
|---|---:|---|
| target_days | 7 | 1–90 |
| lead_days | 1 | 0–30 |

Example:

```http
GET /businesses/3/items/3/intelligence?target_days=7&lead_days=1
```

## 4. Example Response

The following is an illustrative response:

```json
{
  "method": "average",
  "history_days": 10,
  "unit": "ml",
  "daily_forecast": [
    {"date": "2026-12-14", "quantity": 1000},
    {"date": "2026-12-15", "quantity": 1000},
    {"date": "2026-12-16", "quantity": 1000}
  ],
  "days_left": 2.2,
  "unusual_use": {
    "is_unusual": false,
    "percent": 0.0
  },
  "suggested_purchase": 5800
}
```

This example assumes target_days=2 and lead_days=1.

## 5. Response Fields

| Field | Type | Description |
|---|---|---|
| method | string | Forecasting method |
| history_days | integer | Number of valid historical days |
| unit | string | ERP measurement unit |
| daily_forecast | array | Predicted daily consumption |
| days_left | number or null | Estimated days until stock depletion |
| unusual_use | object or null | Statistical consumption anomaly |
| suggested_purchase | number or null | Recommended purchase quantity |

Forecasting methods:

| Code | English | Azerbaijani |
|---|---|---|
| none | Insufficient data | Kifayət qədər məlumat yoxdur |
| average | Historical average | Tarixi orta göstərici |
| weekday | Weekday forecast | Həftənin günlərinə əsaslanan proqnoz |
| model | Machine learning forecast | Maşın öyrənməsi proqnozu |

## 6. Null Handling

When insufficient history is available:

- method is none.
- daily_forecast is empty.
- suggested_purchase is null.
- unusual_use is null.

days_left may be null when depletion cannot be estimated within the forecast horizon.

If current stock is zero, days_left is zero.

unusual_use.percent may be null when the historical reference mean is zero.

Do not display null values as zero.

## 7. React Native Integration

```javascript
const AI_BASE_URL = "http://10.0.2.2:8000";

export async function getInventoryIntelligence(
  businessId,
  inventoryId,
  accessToken,
  targetDays = 7,
  leadDays = 1
) {
  const url =
    `${AI_BASE_URL}/businesses/${businessId}` +
    `/items/${inventoryId}/intelligence` +
    `?target_days=${targetDays}` +
    `&lead_days=${leadDays}`;

  const response = await fetch(url, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      Accept: "application/json",
    },
  });

  if (!response.ok) {
    const error = new Error(
      `Intelligence API error: ${response.status}`
    );

    error.status = response.status;
    throw error;
  }

  return await response.json();
}
```

Use the existing authentication state or secure token storage. Never hardcode JWT tokens.

## 8. Error Handling

| HTTP status | Meaning | Frontend action |
|---|---|---|
| 401 | Missing or invalid JWT | Reauthenticate using the existing login flow |
| 403 | Access forbidden | Display permission error |
| 404 | Resource not found | Display unavailable inventory |
| 422 | Invalid parameters | Validate request values |
| 500 | Intelligence generation failed | Display generic error |
| 502 | ERP request failed | Allow retry |
| 503 | ERP unavailable | Display service unavailable |
| 504 | ERP timeout | Allow retry |

## 9. UI Recommendations

Display:

- Forecasting method
- Historical data availability
- Daily demand forecast chart
- Estimated stock depletion
- Unusual consumption indicator
- Recommended purchase quantity
- Measurement unit

Show a loading indicator while intelligence is being generated. The first request for an item may take longer because model training is performed dynamically.

## 10. Localization

The intelligence endpoint returns machine-readable values rather than English descriptions.

The frontend is responsible for translating labels, statuses, and messages into English and Azerbaijani.

Forecast dates represent the business-local calendar. Avoid converting date-only strings into UTC timestamps for display.

## 11. Development Notes

The AI service is an independent Python application.

The Java ERP remains the source of truth for authentication, authorization, inventory, and historical consumption.

Development sample sales must not be treated as real restaurant sales.