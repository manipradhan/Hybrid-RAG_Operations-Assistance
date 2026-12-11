import logging
import time
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from .workflow.engine import SupportWorkflow
from .observability.telemetry import setup_observability, get_tracer, flush_telemetry

logger = logging.getLogger("support_assistant.api")
app = FastAPI(title="Intelligent Support Operations Assistant", version="1.0.0")
workflow = None

class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    generate_answer: bool = True

@app.on_event("startup")
def startup():
    global workflow
    setup_observability()
    workflow = SupportWorkflow()


@app.on_event("shutdown")
def shutdown():
    flush_telemetry()

@app.middleware("http")
async def request_observability(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid4()))
    start = time.perf_counter()
    tracer = get_tracer()
    with tracer.start_as_current_span("http.server.request") as span:
        span.set_attribute("http.request.method", request.method)
        span.set_attribute("url.path", request.url.path)
        span.set_attribute("support.request_id", request_id)
        try:
            response = await call_next(request)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            span.set_attribute("http.response.status_code", response.status_code)
            response.headers["x-request-id"] = request_id
            logger.info("http_request request_id=%s method=%s path=%s status=%s duration_ms=%s", request_id, request.method, request.url.path, response.status_code, elapsed_ms)
            return response
        except Exception as exc:
            span.record_exception(exc)
            span.set_attribute("error", True)
            logger.exception("http_request_failed request_id=%s", request_id)
            raise

@app.get("/health")
def health():
    return {"status": "ok", "service": "intelligent-support-operations-assistant"}

@app.post("/api/v1/query")
def query(request: QueryRequest):
    try:
        return workflow.run(request.question, generate_answer=request.generate_answer)
    except Exception as exc:
        logger.exception("query_failed")
        raise HTTPException(status_code=500, detail=f"Request processing failed: {type(exc).__name__}")
