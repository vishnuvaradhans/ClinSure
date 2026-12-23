"""Optional progress transport around the same screening service and result contract."""
import asyncio
import json

from starlette.concurrency import run_in_threadpool

from app.services.image_quality import ImageValidationError
from app.services.recorded_screening import receive_and_record as receive_screening


async def screening_events(questionnaire, image, content_type):
    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def emit(stage):
        loop.call_soon_threadsafe(queue.put_nowait, {"type": "progress", "stage": stage})

    async def run():
        try:
            result = await run_in_threadpool(receive_screening, questionnaire, image, content_type, emit)
            await queue.put({"type": "result", "result": result.model_dump(mode="json")})
        except ImageValidationError as exc:
            await queue.put({"type": "error", "message": str(exc), "code": exc.code})
        except Exception:
            await queue.put({"type": "error", "message": "An unexpected server error occurred.", "code": "SCREENING_ERROR"})

    task = asyncio.create_task(run())
    try:
        while True:
            event = await queue.get()
            yield json.dumps(event) + "\n"
            if event["type"] in {"result", "error"}:
                break
    finally:
        # Cancelling the await does not stop an already running thread, but model work
        # remains bounded by its timeout and never persists uploaded images.
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
