# Public Posts Data Service

A small Python backend that demonstrates a practical data-ingestion workflow:

1. Calls the public [JSONPlaceholder Posts API](https://jsonplaceholder.typicode.com/posts).
2. Validates the upstream JSON with Pydantic.
3. Cleans and transforms the text, creates a short summary, and calculates a word count.
4. Saves the transformed records in SQLite using SQLAlchemy.
5. Exposes the stored records through a FastAPI REST API.

The project uses SQLite by default, so you do not need to install or configure a separate database server.

## Features

- Public API integration using `httpx` (no API key required).
- Pydantic validation for every upstream post.
- Data transformation: whitespace normalization, 160-character summary, and word count.
- SQLite persistence with insert-or-update (upsert-style) synchronization.
- FastAPI endpoints with request validation and automatic Swagger documentation.
- Error handling for network failures, unsuccessful upstream status codes, invalid JSON, invalid response schemas, missing records, and database failures.
- Application logs for API fetches, validation, synchronization, and failures.
- Automated tests that mock the upstream API; tests do not require internet access.

## Project structure

```text
python_api_data_service/
├── app/
│   ├── services/
│   │   ├── external_api.py    # HTTP client + upstream response validation
│   │   ├── ingestion.py       # Fetch, transform, and database persistence
│   │   └── transform.py       # Pure data transformation functions
│   ├── config.py              # Environment-based configuration
│   ├── database.py            # SQLAlchemy engine and sessions
│   ├── logging_config.py      # Logging setup
│   ├── main.py                # FastAPI application and endpoints
│   ├── models.py              # SQLite table model
│   └── schemas.py             # Pydantic request/response schemas
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_external_api.py
│   └── test_transform.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Requirements

- Python 3.10 or newer
- pip

## Setup and run

### 1. Download or clone the project

```bash
git clone https://github.com/YOUR_USERNAME/python-api-data-service.git
cd python-api-data-service
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the FastAPI server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Open `http://127.0.0.1:8000/docs` for the interactive Swagger UI, or `http://127.0.0.1:8000/redoc` for ReDoc.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Checks that the application and database are available. |
| `POST` | `/sync` | Fetches posts from JSONPlaceholder, validates, transforms, and saves them. |
| `GET` | `/posts` | Returns saved posts. Supports `limit` and `offset` query parameters. |
| `GET` | `/posts/{post_id}` | Returns one saved post by its JSONPlaceholder ID. |

### Example workflow

First, populate or refresh the local database:

```bash
curl -X POST http://127.0.0.1:8000/sync
```

Example response:

```json
{
  "fetched": 100,
  "created": 100,
  "updated": 0,
  "message": "Posts synchronized successfully"
}
```

Then retrieve saved posts:

```bash
curl "http://127.0.0.1:8000/posts?limit=10&offset=0"
```

Retrieve a particular record:

```bash
curl http://127.0.0.1:8000/posts/1
```

The first synchronization creates records. Later synchronizations update matching records instead of creating duplicates.

## Configuration

The application reads these environment variables and uses the values shown when they are not set:

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./posts.db` | SQLAlchemy database connection URL. |
| `UPSTREAM_API_BASE_URL` | `https://jsonplaceholder.typicode.com` | Public API base URL. |
| `UPSTREAM_TIMEOUT_SECONDS` | `10` | HTTP request timeout. |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, or `ERROR`). |

For local configuration, copy `.env.example` as a reference and set environment variables in your terminal. The project deliberately does not require a dotenv package.

To use PostgreSQL instead of SQLite, install a PostgreSQL driver such as `psycopg[binary]`, then set `DATABASE_URL` to a SQLAlchemy PostgreSQL URL, for example:

```text
postgresql+psycopg://username:password@localhost:5432/posts_db
```

Create the PostgreSQL database before starting the application.

## Run tests

From the project root, run:

```bash
pytest -q
```

The tests use temporary SQLite databases and mocked HTTP responses, so they do not call the real public API and do not modify your local `posts.db` file.

## How the data pipeline works

```text
JSONPlaceholder API
        |
        v
  HTTPX API client
        |
        v
 Pydantic validation
        |
        v
 Data transformation
  - normalize whitespace
  - create summary
  - count words
        |
        v
 SQLAlchemy + SQLite
        |
        v
     FastAPI
  /health  /sync  /posts
```

## Suggested GitHub description

> A Python FastAPI data-ingestion service that fetches public API data, validates it with Pydantic, transforms and stores it in SQLite, and exposes REST endpoints. Includes logging, error handling, and automated tests.

## License

Add a license file before publishing if you intend others to reuse the project. The JSONPlaceholder service is a separate public demo API and is not part of this repository.
