from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import limit_form_requests
from app.database.connection import get_db
from app.database.models import Reservation
from app.schemas.reservation import ReservationCreate, ReservationCreatedResponse
from app.services.notification_service import notify_new_reservation

router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post(
    "",
    response_model=ReservationCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_form_requests("reservation"))],
)
def create_reservation_request(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
) -> ReservationCreatedResponse:
    """Validate and save a customer table reservation request with pending status."""
    if payload.website:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid form submission.",
        )

    reservation = Reservation(
        customer_name=payload.customer_name,
        phone=payload.phone,
        email=str(payload.email) if payload.email else None,
        reservation_date=payload.reservation_date,
        reservation_time=payload.reservation_time,
        guest_count=payload.guest_count,
        special_request=payload.special_request,
        status="pending",
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)

    notify_new_reservation(reservation)

    return ReservationCreatedResponse(
        message="Your request has been received. The restaurant will contact you to confirm.",
        reservation_id=reservation.id,
        status="pending",
    )
