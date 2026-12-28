
# Frontend Integration Guide — V3.1

**API Version: 3.1.0**

## 1. Base URL

Local development:

```text
http://localhost:8000
```

Android emulator:

```text
http://10.0.2.2:8000
```

Physical devices require the host computer's LAN address
and an appropriately exposed API port on a trusted
development network.

The default Docker run configuration binds the API
to localhost only.

LAN access requires additional network configuration.

### Configurable Port

The Docker container supports the PORT environment variable.

The default runtime port is 8000.

If the service is configured to use another port,
the frontend base URL must be updated accordingly.

For example, with PORT=9000:

```text
http://10.0.2.2:9000
```

Production deployments should use the configured HTTPS
service URL rather than a hardcoded development address.

## 2. Authentication

Use the same JWT access token received from the
Java ERP login endpoint.

```http
Authorization: Bearer <accessToken>
```

No separate AI service login or API key is required.

The Python service forwards the JWT to the Java ERP
backend for authentication and authorization.

Business and inventory access permissions are enforced
by the ERP backend.

The frontend must not send shared ERP credentials
or legacy API keys.

Never hardcode or log JWT access tokens.

## 3. Intelligence Endpoint

```http
GET /businesses/{businessId}/items/{inventoryId}/intelligence
```

### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| businessId | integer | Positive ERP business ID |
| inventoryId | integer | Positive ERP inventory ID |

Use the inventory ID, not the product ID.

### Query Parameters

| Parameter | Default | Range |
|---|---:|---|
| target_days | 7 | 1–90 |
| lead_days | 1 | 0–30 |

- target_days: Desired inventory coverage period.
- lead_days: Expected supplier delivery time.

The total forecast horizon is:

```text
Forecast horizon = target_days + lead_days
```

Example:

```http
GET /businesses/3/items/3/intelligence?target_days=7&lead_days=1
```

When sufficient history is available, this request
returns eight daily forecast observations.

## 4. Example Response

The following is an illustrative response:

```json
{
  "method": "average",
  "history_days": 10,
  "unit": "ml",
  "daily_forecast": [
    {"date": "2026-12-15", "quantity": 1000},
    {"date": "2026-12-16", "quantity": 1000},
    {"date": "2026-12-17", "quantity": 1000}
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

The response structure remains compatible with V3.

## 5. Response Fields

| Field | Type | Description |
|---|---|---|
| method | string | Selected forecasting method |
| history_days | integer | Number of valid historical observations |
| unit | string | ERP measurement unit |
| daily_forecast | array | Predicted daily consumption |
| days_left | number or null | Estimated days until stock depletion |
| unusual_use | object or null | Statistical unusual consumption indicator |
| suggested_purchase | number or null | Recommended purchase quantity |

### Daily Forecast Fields

| Field | Type | Description |
|---|---|---|
| date | string | Business-local date in YYYY-MM-DD format |
| quantity | number | Predicted consumption in the inventory unit |

### Unusual Consumption Fields

| Field | Type | Description |
|---|---|---|
| is_unusual | boolean | Whether unusually high consumption was detected |
| percent | number or null | Percentage deviation from the historical reference mean |

A negative percent indicates consumption below the
historical reference mean.

A positive percent does not necessarily indicate
unusual consumption.

Use is_unusual to determine whether an unusual
consumption warning should be displayed.

## 6. Adaptive Forecasting

### Forecasting Method Codes

| Code | English | Azerbaijani |
|---|---|---|
| none | Insufficient data | Kifayət qədər məlumat yoxdur |
| average | Historical average | Tarixi orta göstərici |
| weekday | Weekday forecast | Həftənin günlərinə əsaslanan proqnoz |
| model | Machine learning forecast | Maşın öyrənməsi proqnozu |

### Forecasting Thresholds

| Valid historical days | Forecasting method |
|---|---|
| 0–6 | none |
| 7–20 | average |
| 21–59 | weekday |
| 60+ | Best-performing ML model or statistical baseline |

For items with at least 60 valid historical days,
the service compares:

- Historical Average
- Weekday Average
- Linear Regression
- Random Forest

A machine learning model is selected only if it
outperforms both statistical baselines in backtesting.

Otherwise, the best statistical baseline is selected.

A statistical baseline is preferred when its evaluation
error is equal to that of the best ML model.

Therefore, an inventory item with more than 60 valid
historical days may still return average or weekday.

The frontend must use the returned method value
rather than infer the forecasting method from history_days.

### Historical Data Availability

The ERP request interval is limited to a maximum of
366 inclusive calendar days.

The current incomplete day is excluded from training.

Consequently, history_days cannot exceed 365.

The actual number of valid observations may be lower
because of inventory creation dates, incomplete initial
tracking days, and excluded stockout days.

history_days represents valid historical observations,
not necessarily consecutive calendar days.

## 7. Null and Zero Handling

When fewer than seven valid historical days are available:

- method is none.
- daily_forecast is empty.
- suggested_purchase is null.
- unusual_use is null.

### Stock Depletion

days_left may be null when:

- Historical information is insufficient.
- Stock depletion cannot be estimated within the
  forecast horizon.

If current stock is zero, days_left is zero.

A null value does not mean that stock is unlimited.

### Unusual Consumption

unusual_use may be null when insufficient valid
historical observations are available.

unusual_use.percent may be null when the historical
reference mean is zero.

### Purchase Recommendation

suggested_purchase may be null when insufficient
historical information is available.

A suggested_purchase value of zero means that
no additional purchase is recommended under the
current forecasting assumptions.

Do not display null values as zero.

Do not use truthiness checks to determine whether
a numerical response field is available.

Incorrect:

```javascript
if (data.days_left) {
  // This incorrectly excludes zero.
}
```

Correct:

```javascript
if (data.days_left !== null &&
    data.days_left !== undefined) {
  // Zero is a valid result.
}
```

## 8. React Native Integration

```javascript
const AI_BASE_URL = "http://10.0.2.2:8000";

export async function getInventoryIntelligence(
  businessId,
  inventoryId,
  accessToken,
  targetDays = 7,
  leadDays = 1,
  signal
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
    signal,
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

Use the existing authentication state or secure
token storage.

The optional signal parameter allows request
cancellation when supported by the frontend runtime.

Cancel obsolete requests when the user switches
businesses, inventory items, or screens.

Ensure that a response belonging to a previously
selected item does not overwrite the currently
displayed inventory information.

## 9. Error Handling

| HTTP status | Meaning | Frontend action |
|---|---|---|
| 401 | Missing, invalid, or expired JWT | Use the existing authentication flow |
| 403 | Access forbidden | Display permission error |
| 404 | Resource not found | Display unavailable inventory |
| 422 | Invalid parameters | Validate request values |
| 500 | Intelligence generation failed | Display generic error |
| 502 | ERP request failed | Allow retry |
| 503 | ERP unavailable | Display service unavailable |
| 504 | ERP timeout | Allow retry |

Network errors may occur without an HTTP response.

Handle connection failures and request cancellation
separately from HTTP errors.

Avoid unlimited automatic retries.

Do not automatically retry authentication, permission,
or validation errors.

Use localized error messages instead of displaying
raw backend exceptions.

### ERP Timeout

The default ERP HTTP request timeout is 90 seconds.

It is configurable using ERP_TIMEOUT.

This is an upstream request timeout, not a guaranteed
maximum duration for the complete intelligence request.

The total response time may include multiple ERP
requests, preprocessing, cache waiting, and model training.

Frontend request timeout policies should account for
this behavior and the actual deployment environment.

## 10. Loading and Cache Behavior

The first intelligence request for an inventory item
may take longer because model evaluation and training
are performed dynamically.

Forecasting bundles are cached per business and
inventory item.

Cache entries are refreshed when:

- The business-local analysis date changes.
- Historical consumption changes.
- The cache entry is evicted.
- The intelligence service restarts.

V3.1 supports per-item cache locking.

Concurrent requests for the same item can reuse the
same forecasting bundle when the date and history match.

Different inventory items can be processed concurrently.

A maximum of two model training operations can run
simultaneously per service process.

The frontend should:

- Display a loading indicator during requests.
- Prevent unnecessary duplicate requests.
- Avoid repeatedly fetching intelligence during rendering.
- Refresh intelligence after relevant inventory or
  sales changes.
- Allow the user to retry temporary failures.

A cached model does not mean the entire API response
is cached.

The service still retrieves current ERP information
and checks access permissions.

## 11. Stock Depletion Display

days_left represents the estimated number of days
until the current inventory is depleted.

Fractional values are possible.

Example:

```text
days_left = 0.5
```

This represents approximately half a day of predicted
demand coverage.

It should not be presented as a guaranteed stockout time.

Suggested English labels:

| Condition | Label |
|---|---|
| days_left = 0 | Out of stock |
| days_left is null | Depletion not estimated |
| days_left > 0 | Estimated days remaining |

Forecasting begins from the current business-local date.

The forecast may conservatively include demand
that has already been consumed during the current day.

## 12. Unusual Consumption Display

The unusual consumption indicator evaluates the
latest completed valid consumption day.

It compares that day's consumption with earlier
valid historical observations.

Unusually high consumption is detected when the
observed quantity exceeds the historical mean by
more than two standard deviations.

The current incomplete day is excluded.

Stockout days are also excluded.

Therefore, the evaluated observation is not
necessarily yesterday's consumption.

Do not label this indicator as:

- Today's consumption anomaly
- Real-time anomaly detection

Recommended labels:

| Condition | English | Azerbaijani |
|---|---|---|
| is_unusual = true | Unusually high consumption | Qeyri-adi yüksək istehlak |
| is_unusual = false | No unusually high consumption detected | Qeyri-adi yüksək istehlak aşkarlanmayıb |
| unusual_use is null | Insufficient data | Kifayət qədər məlumat yoxdur |

The current response contract does not expose
the exact evaluated observation date.

The frontend should not infer that date from
the forecast start date.

## 13. Purchase Recommendation Display

The suggested purchase quantity accounts for:

- Forecasted demand
- Target inventory coverage
- Supplier lead time
- Historical demand variability
- Minimum stock threshold
- Current stock

The response uses the inventory measurement unit.

Possible units include:

- g
- kg
- ml
- L
- pcs

### Fractional Purchase Quantities

The API may return fractional purchase quantities.

For divisible units, display the appropriate
decimal precision.

For indivisible units such as pcs, round the
recommended purchase quantity upward.

Example:

```text
API recommendation: 12.4 pcs
Displayed purchase quantity: 13 pcs
```

React Native helper:

```javascript
export function formatPurchaseQuantity(
  quantity,
  unit
) {
  if (quantity === null ||
      quantity === undefined) {
    return null;
  }

  if (unit === "pcs") {
    return Math.ceil(quantity);
  }

  return Number(quantity.toFixed(2));
}
```

Do not round null values.

Do not automatically convert measurement units
without a defined conversion rule.

The recommendation is decision support, not an
automatically created purchase order.

## 14. UI Recommendations

Display the following information where appropriate:

- Forecasting method
- Historical data availability
- Daily demand forecast chart
- Estimated stock depletion
- Unusual consumption indicator
- Recommended purchase quantity
- Measurement unit

Suggested UI sections:

### Demand Forecast

Display forecast dates and predicted consumption
quantities using a line or bar chart.

### Inventory Coverage

Display the estimated days remaining.

### Consumption Warning

Display an unusual consumption warning only when
is_unusual is true.

### Purchase Recommendation

Display the recommended quantity and inventory unit.

### Data Availability

When method is none, explain that additional
historical consumption data is required.

Do not display a forecasting accuracy percentage.

The API does not return a validated confidence
score or real-world forecasting accuracy metric.

## 15. Localization

The intelligence endpoint returns machine-readable
values rather than English descriptions.

The frontend is responsible for translating labels,
statuses, and messages into English and Azerbaijani.

Suggested translations:

| English | Azerbaijani |
|---|---|
| Demand forecast | Tələbat proqnozu |
| Estimated days remaining | Təxmini qalan gün sayı |
| Suggested purchase | Tövsiyə olunan alış miqdarı |
| Historical data | Tarixi məlumatlar |
| Insufficient data | Kifayət qədər məlumat yoxdur |
| Out of stock | Stok tükənib |
| Service unavailable | Xidmət əlçatan deyil |
| Unusually high consumption | Qeyri-adi yüksək istehlak |
| No additional purchase recommended | Əlavə alış tövsiyə edilmir |

Forecast dates represent the business-local calendar.

Avoid converting date-only strings into UTC
timestamps for display.

Preserve the YYYY-MM-DD calendar date or parse it
using an appropriate date-only formatting approach.

## 16. Production and Development Endpoints

The following demonstration endpoints are disabled
by default:

```http
POST /insights
POST /intelligence/demo
```

They can be enabled explicitly for development using:

```env
ENABLE_DEMO_ENDPOINTS=true
```

When disabled, these endpoints return HTTP 404.

The production frontend should use only the
authenticated live intelligence endpoint:

```http
GET /businesses/{businessId}/items/{inventoryId}/intelligence
```

Do not use synthetic demonstration results as
a fallback for unavailable real inventory forecasts.

## 17. Service Health

```http
GET /health
```

Example response:

```json
{
  "status": "healthy"
}
```

This endpoint indicates that the Python intelligence
service is running.

It does not independently verify Java ERP availability
or guarantee successful authenticated requests.

## 18. Development Notes

The AI service is an independent Python application.

The Java ERP remains the source of truth for:

- Authentication
- Authorization
- Business membership
- Inventory quantities
- Minimum stock thresholds
- Historical consumption
- Business timezone

The current consumption reporting implementation
includes sales-related ingredient consumption.

Waste and manual inventory adjustments are not
included in the demand forecasting history.

Development sample sales must not be treated
as real restaurant sales.

Forecasts and purchase recommendations are estimates
and require validation using actual restaurant data.

## 19. V3.1 Compatibility

V3.1 preserves the existing live intelligence
endpoint and response structure.

No additional authentication mechanism is required.

No new mandatory request parameters have been added.

The main behavioral improvements are:

- Bounded historical data retrieval
- Configurable ERP timeout
- Improved forecasting method selection
- Per-item model cache locking
- Bounded concurrent model training
- Development endpoint protection
- Configurable Docker runtime port

Frontend integration should respect the returned
forecasting method, nullable values, business-local
dates, and inventory measurement units.
