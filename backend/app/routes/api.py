from fastapi import APIRouter, Request, HTTPException
from starlette.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.models.screening import ScreeningResult
from app.services.recorded_screening import receive_and_record as receive_screening
from app.services.screening_input import parse_screening, screening_request_schema
from app.services.image_quality import ImageValidationError
from app.services.screening_stream import screening_events


router = APIRouter(prefix="/api")


@router.get("/health", tags=["Infrastructure"])
def health() -> dict[str, str]:
    return {"status": "healthy"}


@router.post(
    "/screening", response_model=ScreeningResult, tags=["Screening contract"],
    openapi_extra={"requestBody": {"required": True, "content": {
        "application/json": {"schema": screening_request_schema()},
        "multipart/form-data": {"schema": {
            "type": "object", "required": ["questionnaire", "image"],
            "properties": {
                "questionnaire": {"type": "string", "description": "JSON matching the application/json screening request schema."},
                "image": {"type": "string", "format": "binary", "description": "One JPEG or PNG, maximum 5 MiB."},
            },
        }},
    }}},
    responses={
        200: {"description": "Screening result. Opt in with Accept: application/x-ndjson for progress events followed by the same result (or a terminal error event).",
              "content": {"application/x-ndjson": {"schema": {"type": "string", "description": "Newline-delimited progress, result or error objects."}}}},
        400: {"description": "Malformed upload"}, 413: {"description": "Upload, dimensions or request too large"}, 415: {"description": "Unsupported format"}, 422: {"description": "Invalid questionnaire or image"}},
)
async def screening(request: Request) -> ScreeningResult:
    questionnaire, image, content_type = await parse_screening(request)
    from app.services.voice_sessions import verify
    verify(questionnaire)
    if request.headers.get("accept") == "application/x-ndjson":
        return StreamingResponse(screening_events(questionnaire, image, content_type),
                                 media_type="application/x-ndjson",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
    try:
        return await run_in_threadpool(receive_screening, questionnaire, image, content_type)
    except ImageValidationError as exc:
        raise HTTPException(exc.status_code, detail={"code": exc.code, "message": str(exc)}) from None
