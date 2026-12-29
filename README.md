# Multi-Tenant FX Conversion & Audit Service

A lightweight backend service for multi-tenant foreign exchange conversions, built with Python and FastAPI. The application allows separate companies to perform currency conversions, retrieve exchange rates from the Frankfurter API, and maintain isolated audit histories of their transactions.

The project includes a Streamlit interface for testing conversions and viewing audit records.

## Features

- **Multi-tenant authentication:** Two simulated companies with independent API keys.
- **Currency conversion:** Convert currencies using live and historical exchange rates from Frankfurter.
- **Audit logging:** Every conversion attempt, including failed requests, is recorded in SQLite.
- **Tenant isolation:** Companies can only access their own conversion history.
- **Financial precision:** Uses Python's `Decimal` to avoid floating-point inaccuracies.
- **Input validation:** Validates amounts, currency codes and requested dates.
- **Error handling:** Handles invalid requests, unavailable exchange rates and upstream API failures.
- **Streamlit interface:** Browser-based interface for performing conversions and viewing audit history.
- **Automated testing:** Includes tests for authentication, conversion accuracy, tenant isolation and error handling.
- **Docker support:** Includes Dockerfile and Docker Compose configuration.

## Architecture

The application follows a simple client-server architecture.

```text
              Streamlit UI
                   |
                   | HTTP Requests
                   |
              FastAPI Backend
                   |
          API Key Authentication
                   |
             Request Handling
                   |
          +--------+--------+
          |                 |
     Frankfurter API    SQLite Database
          |                 |
     Exchange Rates     Audit Records
```

### Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Main programming language |
| FastAPI | Backend REST API |
| SQLite | Audit record storage |
| Frankfurter API | Foreign exchange rates |
| Streamlit | Web-based user interface |
| HTTPX | HTTP requests |
| Pydantic | Request validation |
| Pytest | Automated testing |
| Docker | Containerisation |

## Project Structure

```text
backendtask/
│
├── app/
│   ├── __init__.py
│   ├── main.py          # API endpoints and request handling
│   ├── auth.py          # API key authentication
│   ├── db.py            # SQLite database and audit logging
│   └── fx.py            # Frankfurter API integration
│
├── ui/
│   └── streamlit_app.py # Streamlit frontend
│
├── tests/
│   └── test_api.py      # Automated API tests
│
├── .env                 # Local environment variables (not committed)
├── .env.example         # Example environment configuration
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.13 or compatible Python version
- Git
- Docker Desktop (optional, for containerised execution)

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd backendtask
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
COMPANY_A_API_KEY=your_company_a_secret_key
COMPANY_B_API_KEY=your_company_b_secret_key
FX_BASE_URL=https://api.frankfurter.dev/v1
```

Generate secure API keys using:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Generate a separate key for each company.

**Important:** Never commit your actual `.env` file or expose your API keys publicly.

## Running the Application

The backend and frontend run in separate terminals.

### Start the FastAPI backend

```bash
uvicorn app.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### Start the Streamlit frontend

Open another terminal:

```bash
source .venv/bin/activate
streamlit run ui/streamlit_app.py
```

The frontend will be available at:

`http://localhost:8501`

Enter the API key belonging to the company you want to test.

## API Documentation

All endpoints require authentication through the `X-API-Key` HTTP header.

### Authentication

Each company has an independently configured API key.

Example:

```http
X-API-Key: your_company_api_key
```

The backend identifies the company from its API key rather than accepting a company identifier from the request body.

Invalid or missing keys return HTTP `401 Unauthorized`.

### 1. GET /me

Returns the identity of the authenticated company.

Example:

```bash
curl http://127.0.0.1:8000/me \
-H "X-API-Key: YOUR_API_KEY"
```

Example response:

```json
{
  "company": "company_a"
}
```

### 2. POST /convert

Performs a currency conversion using the Frankfurter exchange rate API.

**Request body:**

```json
{
  "amount": "100",
  "source": "USD",
  "target": "EUR"
}
```

The target currency defaults to EUR if omitted.

An optional date can be provided for historical conversions:

```json
{
  "amount": "100",
  "source": "GBP",
  "target": "EUR",
  "date": "2026-12-24"
}
```

**Example request:**

```bash
curl -X POST http://127.0.0.1:8000/convert \
-H "X-API-Key: YOUR_API_KEY" \
-H "Content-Type: application/json" \
-d '{"amount":"100","source":"USD","target":"EUR"}'
```

**Example response:**

```json
{
  "execution_id": "generated-unique-uuid",
  "company_id": "company_a",
  "created_at": "2026-12-29T18:09:21.892635+00:00",
  "amount": "100",
  "source": "USD",
  "target": "EUR",
  "requested_date": null,
  "rate_date": "2026-12-29",
  "rate": "0.93791",
  "result": "93.79",
  "status": "SUCCESS",
  "error_code": null,
  "raw_request": null
}
```

The returned rate is the exact rate used for the calculation. The conversion result is rounded to two decimal places using `ROUND_HALF_UP`.

### 3. GET /audit

Retrieves the authenticated company's conversion history.

```bash
curl http://127.0.0.1:8000/audit \
-H "X-API-Key: YOUR_API_KEY"
```

The endpoint supports a configurable limit between 1 and 100 records, with a default of 50.

```http
GET /audit?limit=20
```

Each record includes its execution ID, timestamp, conversion details, exchange rate, result and status.

Failed requests are also stored with their corresponding error codes.

**Tenant isolation:** Database queries filter records using the authenticated company ID. Company A cannot retrieve Company B's audit records.

## Audit Logging

SQLite is used to maintain a local record of conversion executions.

Each audit record contains:

- Unique execution ID (UUID)
- Company ID
- UTC creation timestamp
- Original amount
- Source and target currencies
- Requested conversion date
- Actual exchange rate date
- Exchange rate
- Converted result
- Execution status
- Error code
- Raw request for invalid input, where available

Monetary values are stored as text to preserve decimal precision.

Parameterized SQL queries are used when interacting with the database.

## Error Handling

The service uses HTTP status codes to distinguish between different types of failures.

| Status code | Meaning |
|---|---|
| 200 | Successful conversion or audit retrieval |
| 401 | Missing or invalid API key |
| 422 | Invalid input or unavailable exchange rate |
| 502 | Upstream API or external service error |
| 504 | Upstream request timeout |
| 500 | Unexpected internal error |

Failed conversion attempts are recorded in the audit database, allowing companies to review unsuccessful executions as well as successful ones.

## Running Tests

The project uses Pytest for automated testing.

Run:

```bash
python -m pytest -v
```

The test suite covers:

1. Rejection of invalid API keys.
2. Successful currency conversion and tenant isolation.
3. Correct financial rounding using `ROUND_HALF_UP`.
4. Logging of invalid conversion requests.
5. Logging and handling of upstream timeouts.

External exchange-rate requests are mocked during testing, so the tests do not depend on live API availability.

## Running with Docker

The project includes a Dockerfile and Docker Compose configuration to simplify deployment.

Make sure Docker Desktop is running, then execute:

```bash
docker compose up --build
```

The configuration starts:

- FastAPI backend on port `8000`.
- Streamlit frontend on port `8501`.
- A persistent Docker volume for SQLite audit records.

Access the interface at:

`http://localhost:8501`

To stop the containers:

```bash
docker compose down
```

To stop the containers and remove the persistent database volume:

```bash
docker compose down -v
```

**Note:** Removing the volume also deletes the stored audit history.

## Security and Design Decisions

Several decisions were made with multi-tenant financial applications in mind.

**API key authentication:** Each simulated company has an independent secret key. The company identity is determined by the backend, preventing clients from selecting another company's identity through request parameters.

**Constant-time key comparison:** Python's `secrets.compare_digest` is used when comparing API keys.

**Tenant isolation:** Audit retrieval is filtered by the authenticated company directly in the database query.

**Decimal arithmetic:** Financial calculations use `Decimal` rather than floating-point arithmetic to avoid precision issues.

**Auditability:** Both successful and failed conversion attempts are stored with unique execution IDs and timestamps.

**External API reliability:** The Frankfurter client uses request timeouts and one retry for selected upstream failures.

**Database safety:** SQL queries use parameterised inputs to reduce SQL injection risks.

**Container security:** The Docker configuration runs the application under a non-root user and keeps the database in a persistent volume.

## Future Improvements

For a production deployment, the following improvements could be considered:

- Replace SQLite with PostgreSQL for concurrent workloads.
- Implement API key rotation and more advanced credential management.
- Introduce rate limiting to protect the API.
- Add database migrations and stronger schema management.
- Implement structured logging and monitoring.
- Add more comprehensive integration and concurrency tests.
- Introduce role-based access control for larger organisations.
- Add automated deployment and CI/CD pipelines.

## AI Usage

AI coding assistance was used during development for architectural guidance. 

## Conversation 1

**User:**
"is franfurter api good"

**AI Assistant:**

Yes! Frankfurter is a good choice for this project. It is free, open-source, and does not require an API key. It provides current and historical exchange rates from central banks and other financial data providers.

For your FX Conversion and Audit Service, it works well because you can request exchange rates for different currency pairs and historical dates.

A few things to keep in mind:
- It provides reference exchange rates, not live trading prices.
- Rates are updated according to the publishing schedules of their data providers.
- You should handle API errors and timeouts in your backend.
- Using Python's `Decimal` instead of floating-point numbers is important when working with financial calculations.

Overall, it is a suitable API for this assignment.

Documentation: https://frankfurter.dev/

---

## Conversation 2

**User:**
"my docker shows error help"

**AI Assistant:**

No worries! Let's troubleshoot it step by step.

First, make sure your Dockerfile, docker-compose.yml, and .dockerignore files are in the root directory of your project.

Then try running:

```bash
docker compose down
docker compose up --build
```

If the containers still fail, check their logs:

```bash
docker compose logs
```

Some common things to check:

1. Make sure your Dockerfile uses a valid Python base image.
2. Check that `requirements.txt` is copied into the container before installing dependencies.
3. Make sure your application starts using the correct host, such as `0.0.0.0`.
4. Check that the API and Streamlit containers communicate using the correct service name.
5. Make sure your database volume is configured correctly so audit records persist.

If you share the exact error message, I can identify the problem instead of guessing.

---

## Conversation 3

**User:**
"how should i arrange my app files help"

**AI Assistant:**

For this project, I recommend keeping the backend, frontend, and tests separate. You don't need a complicated folder structure for a small service.

A clean structure would look like this:

```text
fx-audit-service/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── auth.py
│   ├── db.py
│   └── fx.py
│
├── ui/
│   └── streamlit_app.py
│
├── tests/
│   └── test_api.py
│
├── .env
├── .env.example
├── .gitignore
├── .dockerignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

Here is what each part does:

- `main.py`: Contains the FastAPI endpoints.
- `auth.py`: Handles API key authentication and identifies companies.
- `db.py`: Handles SQLite database connections and audit records.
- `fx.py`: Communicates with the Frankfurter API and retrieves exchange rates.
- `streamlit_app.py`: Provides the user interface.
- `test_api.py`: Contains automated tests.
- `Dockerfile`: Defines how the application container is built.
- `docker-compose.yml`: Runs the API and frontend together.
- `.env.example`: Shows which environment variables are required without exposing actual credentials.

Keep your secrets in `.env` and make sure it is included in `.gitignore`. Never push real API keys or credentials to GitHub.

This structure is simple, readable, and easy to maintain.

---

## Conversation 4

**User:**
"help me write a readME file for github"

**AI Assistant:**

Of course! Your README should explain what the project does, its technologies, how to install and run it, and which features it supports.

I would structure it like this:

1. Project title and overview.
2. Features.
3. Technologies used.
4. Project structure.
5. Installation instructions.
6. Environment variables.
7. API endpoints and examples.
8. Running with Docker.
9. Running tests.
10. Security and design decisions.

For your project, I would describe it as:

**Multi-Tenant FX Conversion & Audit Service**

A backend service built with FastAPI that allows multiple companies to perform foreign exchange conversions using the Frankfurter API. Each company authenticates using its own API key, and every conversion attempt is recorded in a SQLite audit database.

The service includes:
- Multi-tenant API key authentication.
- Currency conversion with historical exchange rates.
- Financial calculations using Decimal.
- Audit logging for successful and failed requests.
- Company-specific audit history.
- FastAPI backend and Streamlit frontend.
- Automated tests using Pytest.
- Docker and Docker Compose support.

I would also include clear setup instructions, example API requests, and a short explanation of how tenant isolation works.

The goal is to make it possible for someone visiting your GitHub repository to understand the project and run it without needing to ask you for instructions.