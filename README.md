# Tomato Live – Real-Time Food Ordering & Delivery Backend

Tomato Live is a backend application for food ordering and delivery, built using FastAPI, PostgreSQL, Redis, and Celery. It provides JWT authentication, order management, simulated payments, rider assignment, and live rider location tracking.

**Live API:** https://tomato-live-blpi.onrender.com

**Swagger Documentation:** https://tomato-live-blpi.onrender.com/docs

## Tech Stack

- Python
- FastAPI
- PostgreSQL (Neon)
- SQLAlchemy
- Redis (Upstash)
- Celery
- JWT Authentication
- Server-Sent Events (SSE)
- Docker and Docker Compose
- Pytest

## Features

- User registration and login with JWT authentication.
- Role-based users: customer, restaurant, and rider.
- Create, retrieve, and manage food orders.
- Idempotency support for order creation.
- Simulated order payment.
- Order status management.
- Rider assignment.
- Rider location updates and retrieval.
- Real-time order tracking using Server-Sent Events.
- Asynchronous order notification task using Celery.
- Application and database health checks.

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/soura827/tomato-live.git
cd tomato-live
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using the following template:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE
REDIS_URL=redis://127.0.0.1:6379/0
JWT_SECRET_KEY=replace_with_a_secure_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Use your own PostgreSQL and Redis connection details. For hosted Redis with TLS, use the `rediss://` connection URL.

Never commit `.env` or real credentials to GitHub.

### 5. Start PostgreSQL and Redis

If using Docker Compose:

```bash
docker compose up -d
```

### 6. Start the API

```bash
python -m uvicorn app.main:app --reload
```

Open:

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

### 7. Start the Celery worker

In another terminal with the virtual environment activated:

```bash
python -m celery -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register user |
| POST | `/api/auth/login` | Login and obtain JWT |
| GET | `/api/auth/me` | Get authenticated profile |
| POST | `/api/orders` | Create order |
| GET | `/api/orders` | List orders |
| GET | `/api/orders/{order_id}` | Get order details |
| POST | `/api/orders/{order_id}/pay` | Simulate payment |
| POST | `/api/orders/{order_id}/assign-rider` | Assign rider |
| PATCH | `/api/orders/{order_id}/status` | Update order status |
| POST | `/api/orders/{order_id}/location` | Update rider location |
| GET | `/api/orders/{order_id}/location` | Get rider location |
| GET | `/api/orders/{order_id}/track` | Stream live tracking events |
| GET | `/health` | Application health |
| GET | `/health/db` | Database health |

Refer to Swagger for request and response schemas.

## Testing

Run automated tests:

```bash
python -m pytest tests/ -v
```

**Latest local test result:** 7 passed.

- Authentication tests: 4 passed.
- Health endpoint tests: 3 passed.

## Deployment

The application is deployed using:

- Render – FastAPI web service and Celery worker.
- Neon – Hosted PostgreSQL database.
- Upstash – Hosted Redis.

The live application uses environment variables configured in Render.

**Deployment status:** API live, PostgreSQL connected, Redis connected, and Celery worker ready.

Note: The free Render service may spin down after inactivity, resulting in a cold start.

## Test Accounts

No permanent public test accounts are provided. Register a new account through `/api/auth/register` and use the returned credentials to log in.

## Feature Status

| Feature | Status |
|---|---|
| JWT authentication | Implemented |
| Order management | Implemented |
| Simulated payments | Implemented |
| Rider assignment | Implemented |
| Rider location tracking | Implemented |
| SSE tracking | Implemented |
| Celery notification task | Implemented |
| Automated tests | 7 passing |
| Cloud deployment | Live |

## AI Usage Log

AI assistance was used during development for:

- Understanding backend architecture and implementation steps.
- Debugging dependency and deployment errors.
- Reviewing configuration for FastAPI, PostgreSQL, Redis, and Celery.
- Improving documentation and test workflows.

All code was tested locally, and deployment was verified using the live API health endpoints and Swagger documentation.

## Repository

GitHub: https://github.com/soura827/tomato-live

## License

This project was created as a backend development assignment.