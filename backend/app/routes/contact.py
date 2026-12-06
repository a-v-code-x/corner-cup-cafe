from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import limit_form_requests
from app.database.connection import get_db
from app.database.models import ContactMessage
from app.schemas.contact import ContactMessageCreate, ContactMessageCreatedResponse
from app.services.notification_service import notify_new_message

router = APIRouter(prefix="/contact", tags=["Contact"])


@router.post(
    "",
    response_model=ContactMessageCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_form_requests("contact"))],
)
def submit_contact_message(
    payload: ContactMessageCreate,
    db: Session = Depends(get_db),
) -> ContactMessageCreatedResponse:
    """Validate and save a customer contact enquiry."""
    if payload.website:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid form submission.",
        )

    contact_msg = ContactMessage(
        name=payload.name,
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        message=payload.message,
        is_read=False,
    )
    db.add(contact_msg)
    db.commit()
    db.refresh(contact_msg)

    notify_new_message(contact_msg)

    return ContactMessageCreatedResponse(
        message="Thank you for your enquiry. Our team will get back to you soon.",
        message_id=contact_msg.id,
    )
