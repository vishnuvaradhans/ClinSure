"""Persistence runs after the unmodified Phase 5 decision; storage cannot change urgency."""
from app.services.voice_sessions import verify
from app.services.screening import receive_screening
from app.services.case_store import StoreError, save_result


def receive_and_record(request, image=None, content_type=None, on_progress=None):
    metadata = verify(request)
    result = receive_screening(request, image, content_type, on_progress)
    result = result.model_copy(update={"input_metadata": metadata})
    try:
        save_result(result)
        state = "saved"
    except StoreError:
        # A storage outage must not suppress an urgent, already computed referral.
        state = "unavailable"
    return result.model_copy(update={"persistence": state})
