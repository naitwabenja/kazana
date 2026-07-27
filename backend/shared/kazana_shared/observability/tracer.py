"""OpenTelemetry tracing for distributed tracing across services."""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from fastapi import FastAPI


def setup_tracing(
    service_name: str,
    endpoint: str = "http://localhost:4318/v1/traces",
    environment: str = "development",
) -> None:
    """Configure OpenTelemetry tracing for a service."""
    resource = Resource.create(
        attributes={
            "service.name": service_name,
            "deployment.environment": environment,
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint)
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)


def instrument_fastapi(app: FastAPI, service_name: str) -> None:
    """Instrument FastAPI app with OpenTelemetry."""
    FastAPIInstrumentor.instrument_app(app)


def get_tracer(service_name: str) -> trace.Tracer:
    return trace.get_tracer(service_name)