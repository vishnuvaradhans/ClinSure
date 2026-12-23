"""Parse either the existing JSON contract or a bounded multipart submission."""
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from python_multipart.exceptions import MultipartParseError
from starlette.datastructures import UploadFile

from app.config.image_quality import ALLOWED_CONTENT_TYPES, MAX_QUESTIONNAIRE_BYTES, MAX_UPLOAD_BYTES
from app.models.screening import ScreeningRequest, SkinRequest
import json


def validate_questionnaire(data: str | bytes) -> ScreeningRequest | SkinRequest:
    if len(data.encode("utf-8") if isinstance(data, str) else data) > MAX_QUESTIONNAIRE_BYTES:
        raise HTTPException(413, detail={"code": "REQUEST_TOO_LARGE", "message": "Questionnaire data is too large."})
    try:
        try:
            body = json.loads(data)
        except (ValueError, UnicodeError, RecursionError):
            body = None
        schema = SkinRequest if isinstance(body, dict) and "questionnaire" in body else ScreeningRequest
        return schema.model_validate_json(data)
    except ValidationError as exc:
        errors = [{**error, "loc": ("body", *error["loc"])} for error in exc.errors(include_input=False, include_context=False)]
        raise RequestValidationError(errors) from None


async def parse_screening(request: Request) -> tuple[ScreeningRequest | SkinRequest, bytes | None, str | None]:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type == "application/json":
        return validate_questionnaire(await request.body()), None, None
    if media_type != "multipart/form-data":
        raise HTTPException(415, detail={"code": "UNSUPPORTED_CONTENT_TYPE", "message": "Send application/json or multipart/form-data."})

    try:
        async with request.form(max_files=1, max_fields=1, max_part_size=MAX_QUESTIONNAIRE_BYTES) as form:
            if set(form) != {"questionnaire", "image"} or len(form.multi_items()) != 2:
                raise HTTPException(422, detail={"code": "INVALID_MULTIPART", "message": "Provide exactly one questionnaire JSON field and one image file."})
            questionnaire, image = form["questionnaire"], form["image"]
            if not isinstance(questionnaire, str) or not isinstance(image, UploadFile):
                raise HTTPException(422, detail={"code": "IMAGE_INVALID", "message": "Provide questionnaire as JSON text and image as a file."})
            model = validate_questionnaire(questionnaire)
            content_type = (image.content_type or "").lower()
            if content_type not in ALLOWED_CONTENT_TYPES:
                raise HTTPException(415, detail={"code": "IMAGE_INVALID", "message": "Only JPEG and PNG images are supported."})
            # Filenames are intentionally never used as paths or trusted as formats.
            data = await image.read(MAX_UPLOAD_BYTES + 1)
            if len(data) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, detail={"code": "IMAGE_TOO_LARGE", "message": "The image exceeds the 5 MiB upload limit."})
            return model, data, content_type
    except MultipartParseError:
        raise HTTPException(400, detail={"code": "INVALID_MULTIPART", "message": "The upload could not be read. Select the image again and retry."}) from None


def screening_request_schema() -> dict:
    """Inline Pydantic references for the dual-content-type OpenAPI request body."""
    schema = ScreeningRequest.model_json_schema()
    skin = SkinRequest.model_json_schema()
    definitions_skin = skin.pop("$defs")
    definitions = schema.pop("$defs", {})

    def inline(value):
        if isinstance(value, dict):
            if "$ref" in value:
                return inline(definitions[value["$ref"].split("/")[-1]])
            return {key: inline(item) for key, item in value.items()}
        if isinstance(value, list):
            return [inline(item) for item in value]
        return value

    legacy = inline(schema)
    definitions = definitions_skin
    return {"type":"object", "properties":{"symptoms":{"type":"object"}}, "oneOf":[legacy, inline(skin)]}
