# Tip Counts System

Tip Counts System is a Streamlit application for managing staff members and
tracking their tips in USD. The application uses PostgreSQL for persistent
storage and Docker Compose for running the database locally.

## Features

- View the total tip amount for each staff member
- Add tips in USD with two decimal places
- Update a staff member's latest tip
- Add staff members
- Delete staff members with an explicit confirmation step
- Show the number and total value of tips before deleting a staff member
- Automatically delete associated tips when a staff member is deleted

## Technology

- Python 3.11
- Streamlit
- PostgreSQL 16
- psycopg2
- pandas
- Docker Compose

## Project Structure

```text
tip-counts-system/
├── app/
│   ├── db.py
│   └── main.py
├── tests/
│   ├── conftest.py
│   └── test_db.py
├── .env.example
├── .gitignore
├── docker-compose.yml
├── pytest.ini
├── requirements-dev.txt
├── requirements.txt
└── README.md
```

## Prerequisites

Install the following tools before starting:

- Python 3.11 or later
- Docker Desktop
- Git

## Setup

### 1. Create and activate a virtual environment

On macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 2. Install the Python dependencies

```bash
pip install -r requirements.txt
```

Install the test dependencies when developing:

```bash
pip install -r requirements-dev.txt
```

### 3. Create the environment file

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

The default local configuration is:

```env
DB_USER=postgres
DB_PASSWORD=your_password_here
DB_NAME=tip_db
DB_HOST=localhost
DB_PORT=5435
```

Replace `your_password_here` with a secure local password. Do not commit the
`.env` file because it contains database credentials.

### 4. Start PostgreSQL

```bash
docker compose up -d
```

Confirm that the database container is running:

```bash
docker compose ps
```

### 5. Start the Streamlit application

```bash
streamlit run app/main.py
```

Open the local URL displayed by Streamlit, usually:

```text
http://localhost:8501
```

## Database Schema

### `staff`

| Column | Type | Description |
| --- | --- | --- |
| `id` | `SERIAL` | Primary key |
| `name` | `VARCHAR(255)` | Unique staff name |
| `created_at` | `TIMESTAMP` | Creation time |

### `tips`

| Column | Type | Description |
| --- | --- | --- |
| `id` | `SERIAL` | Primary key |
| `staff_id` | `INTEGER` | Staff reference |
| `amount` | `NUMERIC(10, 2)` | Positive tip amount in USD |
| `created_at` | `TIMESTAMP` | Creation time |

`tips.staff_id` references `staff.id` with `ON DELETE CASCADE`. Deleting a
staff member therefore also deletes all of that staff member's tip records.
The application shows the affected tip count and total amount and requires the
staff name to be entered before deletion.

## Database Initialization and Migration

The application initializes the database when Streamlit starts. It creates
missing tables and migrates the previous schema names:

```text
stuff    → staff
stuff_id → staff_id
```

It also converts the tip amount column to:

```sql
NUMERIC(10, 2)
```

If initialization fails, the application displays an error and stops instead
of continuing with an incomplete database schema.

Back up important data before running a new migration.

## Tests

Run the unit tests from the project root:

```bash
pytest
```

The unit tests mock the database connection, so they do not modify the local
PostgreSQL database. They currently cover database initialization and staff
creation, including commits, rollbacks, connection failures, duplicate names,
and staff-name trimming.

## Database Backup

Create a PostgreSQL backup:

```bash
docker compose exec db sh -c \
  'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > backup.sql
```

Keep the backup file in a secure location. It may contain staff and tip data.

## Stopping the Application

Stop Streamlit with `Ctrl+C` in the terminal where it is running.

Stop PostgreSQL:

```bash
docker compose down
```

Do not use the following command unless you intentionally want to delete the
PostgreSQL data volume:

```bash
docker compose down -v
```

## Development Notes

- Tip amounts are stored as decimal USD values, not floating-point database
  values.
- Staff names are trimmed before insertion.
- Duplicate staff names are rejected by the database and displayed as a
  specific error in the application.
- Database writes use transactions and roll back when a database error occurs.
- The latest tip is selected by `created_at DESC, id DESC`.

## Troubleshooting

### The application cannot connect to PostgreSQL

Check that the container is running:

```bash
docker compose ps
```

Check that `.env` contains:

```env
DB_HOST=localhost
DB_PORT=5435
```

Then restart Streamlit.

### Port 5435 is already in use

Change the host-side port in `docker-compose.yml` and update `DB_PORT` in
`.env` to the same value.

### Database initialization failed

Check the Streamlit terminal logs for the PostgreSQL error. Confirm that the
container is running and that the credentials in `.env` match the Docker
Compose configuration.
