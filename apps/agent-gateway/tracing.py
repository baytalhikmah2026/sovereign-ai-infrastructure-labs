"""Lab 83: OpenTelemetry tracing for the agent gateway.

Every /ask becomes one trace: FastAPI makes the first span, our own spans mark each model
call and each tool call, and every outgoing HTTP request (vLLM, MCP servers) gets a child
span from the httpx instrumentation. Spans go to the Collector over OTLP/HTTP; where to
is read from OTEL_EXPORTER_OTLP_ENDPOINT, the service name from OTEL_SERVICE_NAME.
"""
from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode

tracer = trace.get_tracer("meridian.agent-gateway")


def setup_tracing(app: FastAPI) -> None:
    """Send spans in batches, in the background, so a slow Collector never slows an answer."""
    provider = TracerProvider(resource=Resource.create())
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    HTTPXClientInstrumentor().instrument()
    # Health checks and Prometheus scrapes would only add noise to the traces
    FastAPIInstrumentor.instrument_app(app, excluded_urls="healthz,metrics")


def mark_error(span: trace.Span, message: str) -> None:
    span.set_status(Status(StatusCode.ERROR, message))
