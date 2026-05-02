# Authentication API

A FastAPI application that provides user authentication via username/password (JWT) and Google OAuth2.

## Features

- User registration with duplicate and password-length validation
- Username/password login returning a signed JWT bearer token
- Protected routes via JWT middleware
- Google OAuth2 login (creates a local account on first sign-in)
- SQLite database managed automatically on startup

## Prerequisites

- Python 3.11+
- A Google Cloud project with OAuth2 credentials (for the Google login flow)

---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd authentication

python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
# JWT
SECRET_KEY=<generate a long random hex string, e.g. openssl rand -hex 32>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15

# Google OAuth2
GOOGLE_OAUTH_CLIENT_ID=<your Google client ID>
GOOGLE_OAUTH_CLIENT_SECRET=<your Google client secret>
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
SCOPE=openid email profile
```

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Secret used to sign JWT tokens. Use a long random string. |
| `ALGORITHM` | Yes | JWT signing algorithm. Use `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Yes | How long tokens stay valid (e.g. `15`). |
| `GOOGLE_OAUTH_CLIENT_ID` | Yes (OAuth) | Client ID from Google Cloud Console. |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Yes (OAuth) | Client secret from Google Cloud Console. |
| `GOOGLE_REDIRECT_URI` | Yes (OAuth) | Must exactly match the redirect URI registered in Google Cloud Console. |
| `SCOPE` | Yes (OAuth) | OAuth scopes to request. Use `openid email profile`. |

> **Google Cloud setup:** Go to [console.cloud.google.com](https://console.cloud.google.com) → APIs & Services → Credentials → Create OAuth 2.0 Client ID. Add `http://localhost:8000/auth/google/callback` as an authorised redirect URI.

### 4. Run the server

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs (Swagger UI) are at `http://localhost:8000/docs`.

The SQLite database file (`database.db`) is created automatically on first run.

---

## API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/` | No | Health check |
| POST | `/auth/register` | No | Register a new user |
| POST | `/auth/login` | No | Login and receive a JWT token |
| GET | `/auth/google/oauth2/login` | No | Start Google OAuth2 flow |
| GET | `/auth/google/callback` | No | Google OAuth2 callback (handled automatically) |
| GET | `/profile` | Bearer token | Return the current user's profile |

---

## Testing with Postman

### Register a new user

- **Method:** `POST`
- **URL:** `http://localhost:8000/auth/register`
- **Body** → raw → JSON:

```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "supersecret123"
}
```

Expected response `201 Created`:

```json
{
  "id": 1,
  "username": "alice"
}
```

---

### Login

- **Method:** `POST`
- **URL:** `http://localhost:8000/auth/login`
- **Body** → raw → JSON:

```json
{
  "username": "alice",
  "password": "supersecret123"
}
```

Expected response `200 OK`:

```json
{
  "access_token": "<jwt token>",
  "token_type": "bearer"
}
```

Copy the value of `access_token` — you'll need it for protected routes.

---

### Access a protected route (Profile)

- **Method:** `GET`
- **URL:** `http://localhost:8000/profile`
- **Headers** → Add:

| Key | Value |
|---|---|
| `Authorization` | `Bearer <paste your token here>` |

Expected response `200 OK`:

```json
{
  "id": 1,
  "username": "alice"
}
```

If the token is missing or expired you will receive `401 Unauthorized`.

---

### Google OAuth2 login

The Google login flow requires a browser redirect, so it cannot be fully tested with Postman alone.

1. Open `http://localhost:8000/auth/google/oauth2/login` in a browser.
2. Complete the Google sign-in prompt.
3. Google redirects to `/auth/google/callback`, which returns a JWT token the same way as the password login endpoint.

You can then use that token in Postman the same way as described above.

---

## Project Structure

```
authentication/
├── main.py          # App entry point, lifespan, and /profile route
├── auth.py          # /auth/* routes (register, login, Google OAuth2)
├── security.py      # JWT creation/verification, password hashing
├── models.py        # SQLModel schemas (User, UserCreate, UserLogin, UserResponse)
├── database.py      # SQLite engine and session dependency
├── requirements.txt
└── .env             # Environment variables (never commit this)
```
