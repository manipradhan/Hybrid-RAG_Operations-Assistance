"""Centralized application logging, OpenTelemetry tracing and metrics.

Defaults to console exporters so the project works locally without a Collector.
Set OTEL_EXPORTER_OTLP_ENDPOINT to export via OTLP instead.
"""
from __future__ import annotations

import logging
import os
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Any, Callable

_INITIALIZED = False
_LOCK = Lock()
_TRACER = None
_METER = None
_METER_PROVIDER = None
_REQUEST_COUNTER = None
_REQUEST_DURATION = None
_LLM_COUNTER = None
_LLM_DURATION = None
_REVIEW_COUNTER = None
_VALIDATION_FAILURE_COUNTER = None


def _project_root() -> Path:
    # telemetry.py -> observability -> support_assistant -> project root
    return Path(__file__).resolve().parents[2]


class TraceContextFilter(logging.Filter):
    """Attach current trace/span IDs to log records when a span is active."""
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            from opentelemetry import trace
            span_context = trace.get_current_span().get_span_context()
            if span_context and span_context.is_valid:
                record.trace_id = format(span_context.trace_id, "032x")
                record.span_id = format(span_context.span_id, "016x")
            else:
                record.trace_id = "-"
                record.span_id = "-"
        except Exception:
            record.trace_id = "-"
            record.span_id = "-"
        return True


def _init_logging() -> None:
    log_dir = Path(os.getenv("APP_LOG_DIR", str(_project_root() / "logs")))
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    if getattr(root, "_support_assistant_configured", False):
        return

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | "
        "trace_id=%(trace_id)s span_id=%(span_id)s | %(message)s"
    )
    trace_filter = TraceContextFilter()

    def file_handler(filename: str, level: int = logging.INFO):
        handler = RotatingFileHandler(
            log_dir / filename, maxBytes=5 * 1024 * 1024,
            backupCount=5, encoding="utf-8"
        )
        handler.setLevel(level)
        handler.setFormatter(formatter)
        handler.addFilter(trace_filter)
        return handler

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(trace_filter)
    root.addHandler(console)
    root.addHandler(file_handler("application.log"))
    root.addHandler(file_handler("error.log", logging.ERROR))

    workflow_logger = logging.getLogger("support_assistant.workflow")
    workflow_logger.setLevel(logging.INFO)
    workflow_logger.propagate = False
    if not workflow_logger.handlers:
        workflow_handler = file_handler("workflow.log")
        workflow_logger.addHandler(workflow_handler)
        workflow_logger.addHandler(file_handler("error.log", logging.ERROR))
        workflow_logger.addHandler(console)
    root._support_assistant_configured = True


def setup_observability() -> None:
    """Initialize logging, OpenTelemetry SDK providers, exporters and metrics."""
    global _INITIALIZED, _TRACER, _METER, _METER_PROVIDER
    global _REQUEST_COUNTER, _REQUEST_DURATION, _LLM_COUNTER, _LLM_DURATION
    global _REVIEW_COUNTER, _VALIDATION_FAILURE_COUNTER
    with _LOCK:
        if _INITIALIZED:
            return
        _init_logging()
        try:
            from opentelemetry import metrics, trace
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
            from opentelemetry.sdk.metrics import MeterProvider
            from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader, ConsoleMetricExporter

            resource = Resource.create({
                "service.name": os.getenv("OTEL_SERVICE_NAME", "banking-support-assistant"),
                "service.version": "1.0.0",
                "deployment.environment": os.getenv("APP_ENV", "local"),
            })
            endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
            trace_provider = TracerProvider(resource=resource)
            if endpoint:
                from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
                trace_exporter = OTLPSpanExporter(endpoint=endpoint.rstrip("/") + "/v1/traces")
            else:
                trace_exporter = ConsoleSpanExporter()
            trace_provider.add_span_processor(BatchSpanProcessor(trace_exporter))
            trace.set_tracer_provider(trace_provider)

            if endpoint:
                from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
                metric_exporter = OTLPMetricExporter(endpoint=endpoint.rstrip("/") + "/v1/metrics")
            else:
                metric_exporter = ConsoleMetricExporter()
            reader = PeriodicExportingMetricReader(metric_exporter, export_interval_millis=5000)
            meter_provider = MeterProvider(resource=resource, metric_readers=[reader])
            _METER_PROVIDER = meter_provider
            metrics.set_meter_provider(meter_provider)

            _TRACER = trace.get_tracer("support_assistant")
            _METER = metrics.get_meter("support_assistant")
            _REQUEST_COUNTER = _METER.create_counter("support_requests_total", description="Support requests processed")
            _REQUEST_DURATION = _METER.create_histogram("support_request_duration_ms", unit="ms", description="End-to-end support request duration")
            _LLM_COUNTER = _METER.create_counter("llm_invocations_total", description="LLM invocations")
            _LLM_DURATION = _METER.create_histogram("llm_duration_ms", unit="ms", description="LLM invocation duration")
            _REVIEW_COUNTER = _METER.create_counter("human_review_required_total", description="Requests routed to human review")
            _VALIDATION_FAILURE_COUNTER = _METER.create_counter("response_validation_failures_total", description="Responses that failed validation")
        except Exception:
            logging.getLogger(__name__).exception("OpenTelemetry initialization failed; application logging remains enabled")
        _INITIALIZED = True


def get_tracer():
    if not _INITIALIZED:
        setup_observability()
    if _TRACER is None:
        from opentelemetry import trace
        return trace.get_tracer("support_assistant")
    return _TRACER


def get_logger(name: str) -> logging.Logger:
    if not _INITIALIZED:
        setup_observability()
    return logging.getLogger(name)


def trace_function(span_name: str | None = None):
    """Trace a synchronous function, recording duration and exceptions."""
    def decorate(func: Callable):
        name = span_name or func.__qualname__
        @wraps(func)
        def wrapped(*args, **kwargs):
            tracer = get_tracer()
            logger = logging.getLogger("support_assistant.workflow")
            started = perf_counter()
            with tracer.start_as_current_span(name) as span:
                span.set_attribute("code.function", func.__qualname__)
                try:
                    result = func(*args, **kwargs)
                    if isinstance(result, dict):
                        for key in ("category", "priority", "status", "handler", "requires_human_review"):
                            value = result.get(key)
                            if isinstance(value, (str, int, float, bool)):
                                span.set_attribute(f"support.{key}", value)
                    logger.info("workflow_node_completed node=%s duration_ms=%.2f", name, (perf_counter()-started)*1000)
                    return result
                except Exception as exc:
                    span.record_exception(exc)
                    span.set_attribute("error", True)
                    logger.exception("workflow_node_failed node=%s", name)
                    raise
        return wrapped
    return decorate


def record_request(*, category: str, status: str, duration_ms: float, human_review: bool) -> None:
    if not _INITIALIZED:
        setup_observability()
    attrs = {"request.category": category or "UNKNOWN", "request.status": status or "UNKNOWN"}
    if _REQUEST_COUNTER:
        _REQUEST_COUNTER.add(1, attrs)
        _REQUEST_DURATION.record(duration_ms, attrs)
    if human_review and _REVIEW_COUNTER:
        _REVIEW_COUNTER.add(1, {"request.category": category or "UNKNOWN"})


def record_llm(*, model: str, duration_ms: float, success: bool) -> None:
    if not _INITIALIZED:
        setup_observability()
    attrs = {"llm.model": model, "llm.success": success}
    if _LLM_COUNTER:
        _LLM_COUNTER.add(1, attrs)
        _LLM_DURATION.record(duration_ms, attrs)


def record_validation_failure() -> None:
    if not _INITIALIZED:
        setup_observability()
    if _VALIDATION_FAILURE_COUNTER:
        _VALIDATION_FAILURE_COUNTER.add(1)


def flush_telemetry() -> None:
    """Flush batch exporters before short-lived CLI processes exit."""
    try:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        if hasattr(provider, "force_flush"):
            provider.force_flush(timeout_millis=3000)
        if _METER_PROVIDER is not None and hasattr(_METER_PROVIDER, "force_flush"):
            _METER_PROVIDER.force_flush(timeout_millis=3000)
    except Exception:
        logging.getLogger(__name__).exception("Telemetry flush failed")
