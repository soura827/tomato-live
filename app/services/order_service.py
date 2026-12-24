
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.user import User
from app.tasks.order_tasks import send_order_notification


def create_order(
    db: Session,
    customer: User,
    restaurant_id: str,
    items: list,
    idempotency_key: str,
):
    if customer.role != "customer":
        raise HTTPException(403, "Only customers can place orders")

    restaurant = db.query(User).filter(
        User.id == restaurant_id,
        User.role == "restaurant",
        User.is_active.is_(True),
    ).first()

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    if not idempotency_key or len(idempotency_key) > 255:
        raise HTTPException(400, "Invalid Idempotency-Key")

    existing = db.query(Order).filter(
        Order.customer_id == customer.id,
        Order.idempotency_key == idempotency_key,
    ).first()

    if existing:
        return existing

    total = Decimal("0.00")

    for item in items:
        try:
            price = Decimal(str(item["price"]))
            quantity = int(item["quantity"])
        except (KeyError, ValueError, TypeError, InvalidOperation):
            raise HTTPException(422, "Invalid order item")

        if not price.is_finite() or price < 0 or quantity < 1:
            raise HTTPException(422, "Invalid price or quantity")

        total += price * quantity

    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        items=items,
        total=total,
        status="PLACED",
        payment_status="PENDING",
        idempotency_key=idempotency_key,
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    send_order_notification.delay(
        order.id,
        "Your order has been placed successfully!"
    )

    return order


ALLOWED_TRANSITIONS = {
    "PLACED": {"ACCEPTED", "CANCELLED"},
    "ACCEPTED": {"READY", "CANCELLED"},
    "READY": {"PICKED_UP", "CANCELLED"},
    "PICKED_UP": {"DELIVERED"},
}


STATUS_MESSAGES = {
    "ACCEPTED": "Your restaurant has accepted your order!",
    "READY": "Your order is ready for pickup!",
    "PICKED_UP": "Your order has been picked up by the rider!",
    "DELIVERED": "Your order has been delivered successfully!",
    "CANCELLED": "Your order has been cancelled.",
}


def update_order_status(
    db: Session,
    order: Order,
    new_status: str,
    current_user: User,
):
    if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise HTTPException(409, "Invalid order status transition")

    if current_user.role == "customer":
        if current_user.id != order.customer_id or new_status != "CANCELLED":
            raise HTTPException(403, "Not authorized")

    elif current_user.role == "restaurant":
        if current_user.id != order.restaurant_id:
            raise HTTPException(403, "Not authorized")

        if new_status not in {"ACCEPTED", "READY", "CANCELLED"}:
            raise HTTPException(403, "Not authorized")

    elif current_user.role == "rider":
        if current_user.id != order.rider_id:
            raise HTTPException(403, "Not authorized")

        if new_status not in {"PICKED_UP", "DELIVERED"}:
            raise HTTPException(403, "Not authorized")

    else:
        raise HTTPException(403, "Not authorized")

    if new_status == "READY" and order.payment_status != "PAID":
        raise HTTPException(409, "Order payment is not complete")

    order.status = new_status
    db.commit()
    db.refresh(order)

    message = STATUS_MESSAGES.get(new_status)

    if message:
        send_order_notification.delay(order.id, message)

    return order
