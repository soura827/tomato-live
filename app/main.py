from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.orders import router as orders_router  # Add this
from app.core.database import Base, engine
from app.models.user import User
from app.models.order import Order
from app.models.rider_location import RiderLocation
from app.api.rider_tracking import router as rider_tracking_router


app = FastAPI(
    title="Tomato Live API",
    description="Real-time food ordering and delivery backend",
    version="1.0.0",
)

Base.metadata.create_all(bind=engine)

# Register routers
app.include_router(auth_router)
app.include_router(orders_router)  # Add this
app.include_router(rider_tracking_router)

@app.get("/")
def root():
    return {"message": "Tomato Live API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "PostgreSQL",
            "connected": True,
        }

    except SQLAlchemyError:
        return {
            "status": "unhealthy",
            "database": "PostgreSQL",
            "connected": False,
        }