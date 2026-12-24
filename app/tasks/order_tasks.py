from app.core.celery_app import celery_app


@celery_app.task(name="send_order_notification")
def send_order_notification(order_id: str, message: str):
    print(f"[ORDER NOTIFICATION] Order: {order_id}")
    print(f"[MESSAGE] {message}")

    return {
        "order_id": order_id,
        "message": message,
        "status": "sent"
    }