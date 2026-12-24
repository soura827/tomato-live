import asyncio

from fastapi import Request
from fastapi.responses import StreamingResponse
import json
from app.core.redis import redis_client
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.order import Order
from app.models.rider_location import RiderLocation
from app.models.user import User
from app.schemas.rider_location import (
    RiderLocationUpdate,
    RiderLocationResponse,
)

router = APIRouter(prefix="/api", tags=["Rider Tracking"])


@router.post(
    "/orders/{order_id}/location",
    response_model=RiderLocationResponse,
)
def update_rider_location(
    order_id: str,
    data: RiderLocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "rider":
        raise HTTPException(403, "Only riders can update locations")

    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if order.rider_id != current_user.id:
        raise HTTPException(403, "You are not assigned to this order")

    if order.status not in {"PICKED_UP", "DELIVERED"}:
        raise HTTPException(
            409,
            "Location updates are allowed only after pickup",
        )

    location = RiderLocation(
        order_id=order.id,
        rider_id=current_user.id,
        latitude=data.latitude,
        longitude=data.longitude,
    )

    db.add(location)
    db.commit()
    db.refresh(location)

    redis_client.publish(
    f"order:{order.id}:location",
    json.dumps({
        "order_id": order.id,
        "rider_id": current_user.id,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "recorded_at": location.recorded_at.isoformat(),
    }),
)

    return location


@router.get(
    "/orders/{order_id}/location",
    response_model=RiderLocationResponse,
)
def get_rider_location(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if current_user.id not in {
        order.customer_id,
        order.restaurant_id,
        order.rider_id,
    }:
        raise HTTPException(403, "Not authorized")

    location = (
        db.query(RiderLocation)
        .filter(RiderLocation.order_id == order.id)
        .order_by(RiderLocation.recorded_at.desc())
        .first()
    )

    if not location:
        raise HTTPException(404, "No rider location available yet")

    return location

@router.get("/orders/{order_id}/track")
async def stream_rider_location(
    order_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if current_user.id not in {
        order.customer_id,
        order.restaurant_id,
        order.rider_id,
    }:
        raise HTTPException(403, "Not authorized")

    async def event_stream():
        pubsub = redis_client.pubsub()
        channel = f"order:{order_id}:location"

        try:
            await asyncio.to_thread(pubsub.subscribe, channel)

            yield "event: connected\ndata: {\"message\": \"Tracking connected\"}\n\n"

            while not await request.is_disconnected():
                message = await asyncio.to_thread(
                    pubsub.get_message,
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )

                if message and message["type"] == "message":
                    yield f"event: location\ndata: {message['data']}\n\n"
                else:
                    yield ": keep-alive\n\n"

        finally:
            await asyncio.to_thread(pubsub.unsubscribe, channel)
            await asyncio.to_thread(pubsub.close)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
