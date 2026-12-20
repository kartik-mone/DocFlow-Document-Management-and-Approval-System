# DocFlow: Document Management and Approval System

[![CI](https://github.com/kartik-mone/DocFlow-Document-Management-and-Approval-System/actions/workflows/ci.yml/badge.svg)](https://github.com/kartik-mone/DocFlow-Document-Management-and-Approval-System/actions/workflows/ci.yml)


DocFlow is a backend REST API where employees upload documents, managers approve or reject them, and admins manage users and reports. Every important action is recorded in an audit log, and email notifications are sent at key steps.

Built with **FastAPI, PostgreSQL, SQLAlchemy, JWT and Docker**.

---

## Table of contents

1. [Features](#features)
2. [Roles](#roles)
3. [How the workflow works](#how-the-workflow-works)
4. [Tech stack](#tech-stack)
5. [Project structure](#project-structure)
6. [Getting started with Docker (recommended)](#getting-started-with-docker-recommended)
7. [Running locally without Docker](#running-locally-without-docker)
8. [Configuration (.env)](#configuration-env)
9. [API overview](#api-overview)
10. [Using the API](#using-the-api)
11. [Testing with Postman](#testing-with-postman)
12. [Database](#database)
13. [Email notifications](#email-notifications)
14. [Security](#security)
15. [Useful commands](#useful-commands)
16. [Troubleshooting](#troubleshooting)
17. [Limitations and roadmap](#limitations-and-roadmap)
18. [Documentation](#documentation)

---

## Features

- Signup with an automatically generated **Employee ID** (`EMP0001`, `EMP0002`, ...)
- Login with **email or Employee ID** and password
- **JWT authentication** (tokens expire after 30 minutes)
- Passwords hashed with **Argon2**
- **Role-based access control**: employee, manager, admin
- Document upload (PDF, DOCX, XLSX, PNG, JPG, JPEG, up to 10 MB), download and version tracking
- Approval workflow: `DRAFT → PENDING → APPROVED / REJECTED`
- Managers must give a short reason (5 to 200 characters) when rejecting
- Employees see the status and the rejection reason, and can **re-upload** a rejected document
- **Email notifications** to managers (new submission) and to the employee (decision)
- **Audit log** of signups, logins, uploads, submissions, decisions and role changes
- Admin dashboard (users and document counts) and activity report
- Runs with **Docker Compose** (API and PostgreSQL together)

---

## Roles

| Role | What they can do |
|---|---|
| **Employee** | Sign up, log in, upload documents, submit them for approval, view their own documents and statuses, re-upload rejected documents |
| **Manager** | See pending documents, download them, approve or reject (with a reason) |
| **Admin** | Change user roles, activate or deactivate accounts, view the dashboard and the activity report |

Every new signup is an **employee**. An admin changes the role through the API. The first admin is created with the `create_admin.py` script.

---

## How the workflow works

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Employee uploads
    DRAFT --> PENDING: Employee submits
    PENDING --> APPROVED: Manager approves
    PENDING --> REJECTED: Manager rejects with reason
    REJECTED --> DRAFT: Employee re-uploads
```

Example with an employee named Rahul:

1. Rahul signs up and receives his Employee ID, then logs in with his email or Employee ID.
2. He uploads a document (status `DRAFT`) and submits it (status `PENDING`).
3. Every active manager receives an email.
4. A manager approves it, or rejects it with a short message.
5. Rahul receives an email with the result.
6. If it was rejected, Rahul sees the status and the message when he logs in, re-uploads a corrected file and submits again.
7. Every step is recorded in the audit log.

---

## Tech stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Programming language |
| FastAPI | REST API framework |
| Pydantic | Request validation |
| SQLAlchemy 2.0 | ORM and database access |
| PostgreSQL | Database |
| PyJWT | JSON Web Tokens |
| Argon2 | Password hashing |
| SMTP (smtplib) | Email notifications |
| Docker and Docker Compose | Containerization |
| Postman | API testing |

---

## Project structure

```text
docflow/
├── app/
│   ├── main.py                      # Entry point: creates tables, registers routers
│   ├── config.py                    # Reads settings from .env
│   ├── database.py                  # Database engine, session, get_db()
│   ├── models/
│   │   └── __init__.py              # Tables: User, Document, AuditLog
│   ├── schemas/
│   │   └── auth.py                  # Request validation models
│   ├── controllers/
│   │   ├── auth_controller.py       # /auth/signup, /auth/login
│   │   ├── document_controller.py   # /documents/...
│   │   └── user_controller.py       # /admin/...
│   ├── services/
│   │   ├── auth_service.py          # Signup and login logic
│   │   └── document_service.py      # Upload, submit, approve, reject logic
│   ├── core/
│   │   ├── security.py              # Password hashing, JWT creation
│   │   └── permissions.py           # Token check and role check
│   └── utils/
│       ├── email.py                 # Sends email
│       └── file_handler.py          # Validates and saves uploads
├── docs/                            # Extra documentation
├── create_admin.py                  # Makes an existing account the first admin
├── Dockerfile                       # Builds the API image
├── docker-compose.yml               # Runs the API and PostgreSQL together
├── .dockerignore
├── .env.example                     # Template for your own .env
├── .gitignore
└── requirements.txt
```

The code follows a layered design: **Controller** (receives the request) → **Schema** (validates it) → **Service** (business rules) → **Model** (database tables).

---

## Getting started with Docker (recommended)

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop) (or Docker Engine with the Compose plugin), running
- Git

### Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/docflow.git
   cd docflow
   ```

2. **Create your `.env` file** from the template
   ```bash
   # macOS / Linux / Git Bash
   cp .env.example .env
   # Windows PowerShell
   copy .env.example .env
   ```

3. **Edit `.env`**. At minimum set:
   - `DB_PASSWORD`: a password for the Docker database (letters, numbers and underscores only)
   - `SECRET_KEY`: generate one with
     ```bash
     python -c "import secrets; print(secrets.token_hex(32))"
     ```

4. **Build and start**
   ```bash
   docker compose up -d --build
   ```

5. **Check that it is running**
   ```bash
   docker compose ps
   docker compose logs api
   ```
   You should see `Application startup complete`.

6. **Open the interactive docs** at <http://localhost:8000/docs>

7. **Create the first admin**
   - Sign up through `POST /auth/signup`.
   - Then run:
     ```bash
     docker compose exec api python create_admin.py your@email.com
     ```

The tables are created automatically on the first start.

---

## Running locally without Docker

1. Install **Python 3.12 or newer** and **PostgreSQL**.
2. Create the database and user (for example in pgAdmin or `psql`):
   ```sql
   CREATE USER docflow_user WITH PASSWORD 'your_password';
   CREATE DATABASE docflow OWNER docflow_user;
   ```
3. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```
4. Install the libraries:
   ```bash
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and set `DATABASE_URL` and `SECRET_KEY`.
   If your database password contains special characters, URL-encode them (for example `@` becomes `%40`).
6. Start the server:
   ```bash
   uvicorn app.main:api --reload
   ```
7. Open <http://127.0.0.1:8000/docs> and create the admin with `python create_admin.py your@email.com`.

---

## Configuration (.env)

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Local run only | SQLAlchemy connection string, for example `postgresql+psycopg://docflow_user:password@localhost:5432/docflow`. Docker Compose sets its own value automatically |
| `DB_PASSWORD` | Docker only | Password for the PostgreSQL container. Use only letters, numbers and underscores. Don't change it after the first start, unless you also run `docker compose down -v` |
| `SECRET_KEY` | Yes | Secret used to sign JWT tokens. Keep it private |
| `SMTP_HOST` | No | Mail server, for example `smtp.gmail.com`. If empty, emails are printed in the server log instead of being sent |
| `SMTP_PORT` | No | Default `587` |
| `SMTP_USER` | No | Sender email address |
| `SMTP_PASSWORD` | No | Password for sending. For Gmail, use an **App Password** (needs 2-Step Verification), not your normal password |

**Never commit your `.env` file.** It is listed in `.gitignore`.

---

## API overview

Base URL: `http://localhost:8000`. Interactive docs: `/docs`.

| Method | URL | Who | Description |
|---|---|---|---|
| POST | `/auth/signup` | Public | Register and receive an Employee ID |
| POST | `/auth/login` | Public | Log in and receive a JWT |
| POST | `/documents` | Any logged-in user | Upload a document (form-data: `title`, `file`) |
| GET | `/documents` | Any logged-in user | List your own documents |
| POST | `/documents/{id}/submit` | Owner | Submit a DRAFT for approval |
| PUT | `/documents/{id}/reupload` | Owner | Replace a rejected file (form-data: `file`) |
| GET | `/documents/{id}/download` | Owner, manager, admin | Download the file |
| GET | `/documents/pending` | Manager, admin | List documents waiting for approval |
| POST | `/documents/{id}/approve` | Manager | Approve a pending document |
| POST | `/documents/{id}/reject` | Manager | Reject with a message (5 to 200 characters) |
| PATCH | `/admin/users/{employee_id}` | Admin | Change a user's role or activate or deactivate |
| GET | `/admin/dashboard` | Admin | Total users, total documents, pending, approved and rejected counts |
| GET | `/admin/activity` | Admin | Latest 100 audit entries (optional `?user_id=`) |

---

## Using the API

### 1. Sign up

`POST /auth/signup`

```json
{
  "first_name": "Rahul",
  "last_name": "Patil",
  "email": "rahul@example.com",
  "password": "Test@1234",
  "confirm_password": "Test@1234"
}
```

Response:

```json
{"message": "Signup successful", "employee_id": "EMP0003"}
```

### 2. Log in

`POST /auth/login`

```json
{"identifier": "rahul@example.com", "password": "Test@1234"}
```

`identifier` can be the email or the Employee ID. Response:

```json
{"access_token": "eyJhbGciOi...", "token_type": "bearer"}
```

### 3. Use the token

Send it on every protected request:

```text
Authorization: Bearer <access_token>
```

- **Postman:** Authorization tab, type **Bearer Token**, paste the token.
- **Swagger (`/docs`):** click **Authorize** and paste the token only (without the word Bearer).

Tokens expire after 30 minutes. Log in again for a new one.

### 4. Example with curl

Works in macOS, Linux and Git Bash. In Windows PowerShell use `curl.exe` and escape the JSON quotes, or use Postman.

```bash
# Log in
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"rahul@example.com","password":"Test@1234"}'

# Upload a document
curl -X POST http://localhost:8000/documents \
  -H "Authorization: Bearer <token>" \
  -F "title=My ID Proof" \
  -F "file=@./id_proof.pdf"

# Submit it for approval
curl -X POST http://localhost:8000/documents/1/submit \
  -H "Authorization: Bearer <token>"
```

### Error codes

| Code | Meaning |
|---|---|
| 400 | A rule was broken, for example wrong document status, bad file type or file too large |
| 401 | Token missing, invalid or expired, or wrong login details |
| 403 | Your role is not allowed to use this API |
| 404 | Not found, or you are not allowed to see it |
| 409 | Email already registered |
| 422 | Invalid input, for example short password or missing field |

Errors are returned as `{"detail": "message"}`.

---

## Testing with Postman

1. Sign up three accounts: an admin, a manager and an employee.
2. Make the first one an admin: `docker compose exec api python create_admin.py admin@example.com`.
3. Log in as the admin and change the second user's role:
   `PATCH /admin/users/EMP0002` with `{"role": "manager", "is_active": true}`.
4. Log in as each user and keep the three tokens.
5. Run the workflow:

| # | As | Request |
|---|---|---|
| 1 | Employee | `POST /documents` (form-data `title`, `file`) |
| 2 | Employee | `POST /documents/1/submit` |
| 3 | Manager | `GET /documents/pending` |
| 4 | Manager | `POST /documents/1/reject` with `{"message": "Signature is missing."}` |
| 5 | Employee | `GET /documents` (shows status and reason) |
| 6 | Employee | `PUT /documents/1/reupload` (form-data `file`), then submit again |
| 7 | Manager | `POST /documents/1/approve` |
| 8 | Admin | `GET /admin/dashboard` and `GET /admin/activity` |

6. Error cases to try: duplicate email (409), wrong password (401), an employee calling approve (403), approving twice (400), a rejection message that is too short (422) and uploading an `.exe` file (400).

---

## Database

Three tables, created automatically on startup:

| Table | Stores |
|---|---|
| `users` | Name, email (unique), Employee ID (unique), password hash, role, active flag |
| `documents` | Owner, title, original file name, stored file path, status, rejection reason, version |
| `audit_logs` | Which user did what, details, and when |

Uploaded files are stored in the `uploads/` folder under random names. The database keeps only the path.

### Viewing the Docker database

**pgAdmin:** register a server with host `localhost`, port **5433**, database `docflow`, user `docflow_user` and your `DB_PASSWORD`.

**Command line:**

```bash
docker compose exec db psql -U docflow_user -d docflow
```

```sql
\dt
SELECT id, employee_id, email, role FROM users;
SELECT id, title, status, version FROM documents;
SELECT * FROM audit_logs ORDER BY id DESC LIMIT 10;
\q
```

Data is kept in Docker volumes (`pgdata` and `uploads`) and survives `docker compose down`.

---

## Email notifications

| Event | Recipients |
|---|---|
| An employee submits a document | Every active manager |
| A manager approves or rejects | The document owner (with the reason when rejected) |

To send real email with Gmail:

1. Turn on **2-Step Verification** for the Gmail account.
2. Create an **App Password** at <https://myaccount.google.com/apppasswords>.
3. Set `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER=<your address>` and `SMTP_PASSWORD=<app password>` in `.env`.
4. Restart: `docker compose up -d`.

Without SMTP settings, emails are printed in the API log (`docker compose logs -f api`). Emails are sent in the background after the response, and failed emails are not retried.

---

## Security

- Passwords are hashed with Argon2 and never stored in plain text.
- Login errors use one generic message, so attackers can't tell which part was wrong.
- JWT tokens are signed and expire after 30 minutes. The role is read from the database on every request, so deactivating a user takes effect immediately.
- Role checks happen on the server for every protected API.
- Uploads are limited to allowed types and 10 MB, and are saved under random names.
- A user without access to a document gets `404`, so document IDs can't be probed.
- Database queries are parameterized (SQLAlchemy), which prevents SQL injection.
- The Docker image runs as a non-root user.
- Secrets live in `.env`, which is excluded from Git. If a secret is ever committed, change it, because deleting the file does not remove it from Git history.

---

## Useful commands

| Task | Command |
|---|---|
| Start | `docker compose up -d` |
| Stop (keeps data) | `docker compose down` |
| Rebuild after code changes | `docker compose up -d --build` |
| Live API logs | `docker compose logs -f api` |
| Status of containers | `docker compose ps` |
| Create an admin | `docker compose exec api python create_admin.py you@email.com` |
| Delete the Docker database and uploads | `docker compose down -v` |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `port is already allocated` on 8000 | Stop any local `uvicorn` server |
| The API container keeps restarting | Run `docker compose logs api`. Usually `SECRET_KEY` or `DB_PASSWORD` is missing in `.env` |
| Password authentication failed (Docker) | You changed `DB_PASSWORD` after the first start. Run `docker compose down -v` and start again (this deletes the data) |
| Password authentication failed (local) | The password in `DATABASE_URL` doesn't match PostgreSQL. Encode special characters, for example `@` as `%40` |
| `docker` is not recognized | Install Docker Desktop and reopen your terminal |
| 401 on every request | The token expired or was copied with quotes or spaces. Log in again |
| 403 on admin or manager APIs | The role isn't set. Use `create_admin.py`, then `PATCH /admin/users/...` |
| No emails arrive | Check the SMTP values, use a Gmail App Password and read `docker compose logs api` |
| pgAdmin can't connect to the Docker database | Use port **5433**, and check that `docker compose ps` shows `db` as healthy |

---

## Limitations and roadmap

Current limitations:

- No refresh tokens or logout, so a token is valid until it expires
- Emails use FastAPI background tasks, so they are lost if the server stops and are not retried
- Tables are created with `create_all`, with no migrations
- File type is checked by extension only
- No rate limiting on login and no forgot-password flow
- Old uploaded files are not deleted after a re-upload
- No automated tests yet

Ideas for next steps:

- [ ] Pytest tests for the main workflow
- [ ] GitHub Actions: build the Docker image and run tests on every push
- [ ] Alembic database migrations
- [ ] Refresh tokens and logout
- [ ] Redis and Celery for reliable email delivery
- [ ] Forgot-password by email
- [ ] Search and filters for documents

---

## Documentation

Further documents are available in the [`docs/`](docs/) folder:

- **Working documentation:** how the application works internally
- **API documentation:** how to use every API, with example requests and responses

---

## License

Add a license of your choice (for example MIT) before sharing this project publicly.

## Author

Your Name · [GitHub](https://github.com/kartik-mone)
