
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.order import Order
from app.models.user import User
from app.schemas.order import OrderCreate, OrderResponse, OrderStatusUpdate
from app.services.order_service import create_order, update_order_status

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=201)
def place_order(
    data: OrderCreate,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_order(
        db, current_user, data.restaurant_id, data.items, idempotency_key
    )


@router.get("", response_model=list[OrderResponse])
def list_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Order)

    if current_user.role == "customer":
        query = query.filter(Order.customer_id == current_user.id)
    elif current_user.role == "restaurant":
        query = query.filter(Order.restaurant_id == current_user.id)
    elif current_user.role == "rider":
        query = query.filter(Order.rider_id == current_user.id)
    else:
        raise HTTPException(403, "Not authorized")

    return query.order_by(Order.created_at.desc()).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if current_user.id not in {
        order.customer_id, order.restaurant_id, order.rider_id
    }:
        raise HTTPException(403, "Not authorized")

    return order


@router.post("/{order_id}/pay", response_model=OrderResponse)
def simulate_payment(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if current_user.role != "customer" or current_user.id != order.customer_id:
        raise HTTPException(403, "Only the order owner can pay")

    if order.payment_status == "PAID":
        return order

    if order.status not in {"PLACED", "ACCEPTED"}:
        raise HTTPException(409, "Payment is not allowed at this order stage")

    order.payment_status = "PAID"
    db.commit()
    db.refresh(order)

    return order


@router.post("/{order_id}/assign-rider", response_model=OrderResponse)
def assign_rider(
    order_id: str,
    rider_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if current_user.role != "restaurant" or current_user.id != order.restaurant_id:
        raise HTTPException(403, "Only the restaurant can assign a rider")

    if order.status != "READY":
        raise HTTPException(409, "Rider can only be assigned to READY orders")

    if order.rider_id is not None:
        raise HTTPException(409, "A rider is already assigned")

    rider = db.query(User).filter(
        User.id == rider_id,
        User.role == "rider",
        User.is_active.is_(True),
    ).first()

    if not rider:
        raise HTTPException(404, "Active rider not found")

    order.rider_id = rider.id
    db.commit()
    db.refresh(order)

    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
def change_order_status(
    order_id: str,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(404, "Order not found")

    return update_order_status(db, order, data.status, current_user)
