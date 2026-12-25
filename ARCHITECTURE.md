
# Tomato Live - System Architecture
## 1. Project Overview

Tomato Live is a real-time food ordering and delivery backend built using FastAPI, PostgreSQL, Redis, and Celery.

The system supports user authentication, order management, simulated payments, rider assignment, location tracking, and real-time tracking updates using Server-Sent Events (SSE).

## 2. Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend API | FastAPI | REST API and SSE endpoints |
| Database | PostgreSQL | Persistent application data |
| ORM | SQLAlchemy | Database operations and models |
| Authentication | JWT | Secure user authentication |
| Password Hashing | pwdlib with Argon2 | Password protection |
| Cache and Messaging | Redis | Pub/Sub and Celery broker |
| Background Tasks | Celery | Asynchronous order notifications |
| Validation | Pydantic | Request and response validation |
| Testing | Pytest | Automated API tests |
| Containerization | Docker Compose | Local PostgreSQL and Redis |
| Hosting | Render | Backend deployment |
| Database Hosting | Neon | Managed PostgreSQL |
| Redis Hosting | Upstash | Managed Redis |

## 3. High-Level Architecture

```mermaid
flowchart TD
    A[Client / Swagger UI] --> B[FastAPI Application]

    B --> C[Authentication API]
    B --> D[Order API]
    B --> E[Rider Tracking API]

    C --> F[JWT Security]
    D --> G[Order Service]
    E --> H[Tracking Service]

    G --> I[(PostgreSQL)]
    H --> I

    H --> J[Redis Pub/Sub]
    J --> K[SSE Stream]
    K --> A

    G --> L[Celery Task]
    L --> M[Redis Broker]
    M --> N[Celery Worker]
    N --> O[Order Notification Task]
```

## 4. Main Application Components

### 4.1 Authentication

The authentication module provides:

- User registration.
- User login.
- JWT access token generation and validation.
- Password hashing using Argon2.
- Role-based access for customers, restaurants, and riders.
- Authenticated user profile retrieval.

### 4.2 Order Management

The order module supports:

- Creating orders.
- Retrieving orders.
- Updating order status.
- Simulated payment processing.
- Rider assignment.
- Idempotent order creation.

An idempotency constraint on customer ID and idempotency key helps prevent duplicate order creation for the same customer and key.

### 4.3 Rider Tracking

The rider tracking module provides:

- Rider location updates.
- Order-specific location retrieval.
- Authorization checks for order participants.
- Location persistence in PostgreSQL.
- Redis Pub/Sub for location broadcasting.
- SSE streams for real-time location updates.

When an assigned rider updates their location, the application stores it in PostgreSQL and publishes the update to an order-specific Redis channel.

Authorized clients connected to the SSE endpoint receive location events.

### 4.4 Background Processing

Celery handles asynchronous order notification tasks.

Redis acts as the Celery message broker and result backend.

The current notification task logs the order notification and returns its result. It is a demonstration implementation and does not send actual email or SMS notifications.

## 5. Database Design

The application uses three main database tables.

### 5.1 Users Table

| Column | Description |
|---|---|
| id | Primary key |
| email | Unique user email |
| full_name | User's full name |
| hashed_password | Hashed password |
| role | Customer, restaurant, or rider |
| is_active | Account status |
| created_at | Account creation timestamp |

### 5.2 Orders Table

| Column | Description |
|---|---|
| id | Primary key |
| customer_id | Foreign key referencing users.id |
| restaurant_id | Foreign key referencing users.id |
| rider_id | Nullable foreign key referencing users.id |
| items | Order items stored as JSON |
| total | Order total |
| status | Current order status |
| payment_status | Payment status |
| idempotency_key | Duplicate order prevention key |
| created_at | Order creation timestamp |
| updated_at | Last update timestamp |

A unique constraint is applied to customer_id and idempotency_key.

### 5.3 Rider Locations Table

| Column | Description |
|---|---|
| id | Primary key |
| order_id | Foreign key referencing orders.id |
| rider_id | Foreign key referencing users.id |
| latitude | Rider latitude |
| longitude | Rider longitude |
| recorded_at | Location recording timestamp |

### 5.4 Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ ORDERS : serves
    USERS o|--o{ ORDERS : delivers
    ORDERS ||--o{ RIDER_LOCATIONS : records
    USERS ||--o{ RIDER_LOCATIONS : updates

    USERS {
        string id PK
        string email UK
        string full_name
        string hashed_password
        string role
        boolean is_active
        datetime created_at
    }

    ORDERS {
        string id PK
        string customer_id FK
        string restaurant_id FK
        string rider_id FK
        json items
        decimal total
        string status
        string payment_status
        string idempotency_key
        datetime created_at
        datetime updated_at
    }

    RIDER_LOCATIONS {
        string id PK
        string order_id FK
        string rider_id FK
        float latitude
        float longitude
        datetime recorded_at
    }
```

## 6. Real-Time Tracking Workflow

1. An authenticated rider updates their assigned order's location.
2. The API validates the rider's role and order assignment.
3. The location is stored in PostgreSQL.
4. The application publishes the location update to Redis Pub/Sub.
5. Authorized clients connect to the order's SSE tracking endpoint.
6. The API streams location events to connected clients.
7. Keep-alive messages help maintain the SSE connection.

## 7. Deployment Architecture

The application is deployed using the following services:

- **Render:** Hosts the FastAPI application and Celery worker.
- **Neon:** Provides managed PostgreSQL database hosting.
- **Upstash:** Provides managed Redis with TLS connections.
- **GitHub:** Stores the source code and deployment repository.

The current deployment runs the Celery worker alongside the API process in the Render service to work within the available free-tier setup.

The application uses environment variables for database credentials, Redis connection details, and JWT configuration. Secrets are not committed to the repository.

## 8. Design Decisions and Trade-offs

### REST API

FastAPI REST endpoints provide a straightforward interface for authentication, order management, and tracking operations.

### Server-Sent Events

SSE was selected for server-to-client live tracking updates because the tracking use case primarily streams updates from the server to clients. WebSockets were not required for this implementation.

### Redis Pub/Sub

Redis Pub/Sub provides lightweight real-time message broadcasting without requiring clients to repeatedly poll the database.

### PostgreSQL

PostgreSQL provides persistent storage, relational integrity, and structured querying for users, orders, and rider locations.

### Celery

Celery separates notification processing from the main API request flow. The current notification implementation is a demonstration task.

### Simulated Payments

Payment processing is simulated. A real payment gateway has not been integrated.

### Free-Tier Deployment

The project uses free-tier hosting services for demonstration and evaluation. Cold starts, resource limits, and running the worker alongside the API are deployment trade-offs. This setup is not intended to represent a production-scale deployment.

## 9. Testing

Automated tests are implemented using Pytest.

The current test suite covers:

- Root endpoint.
- Health endpoint.
- Database health endpoint.
- User registration.
- Duplicate registration.
- Successful login.
- Invalid password login.
- Authenticated profile retrieval.

Latest verified test result: **7 passed**.

## 10. Future Improvements

- Integrate a real payment gateway.
- Implement actual email or SMS notifications.
- Add more comprehensive order and tracking integration tests.
- Run Celery workers as separate production services.
- Add monitoring, structured logging, and retry policies.
- Improve scalability and production deployment configuration.

## 11. Project Repository

GitHub: https://github.com/soura827/tomato-live

Live API: https://tomato-live-blpi.onrender.com

Swagger Documentation: https://tomato-live-blpi.onrender.com/docs