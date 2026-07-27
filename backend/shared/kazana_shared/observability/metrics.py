"""Prometheus metrics for monitoring service health and performance."""

from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, generate_latest

# HTTP request metrics
http_requests_total = Counter(
    "kazana_http_requests_total",
    "Total HTTP requests",
    ["service", "method", "endpoint", "status"],
)

http_request_duration_seconds = Histogram(
    "kazana_http_request_duration_seconds",
    "HTTP request duration",
    ["service", "method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Business metrics
active_users_gauge = Gauge("kazana_active_users", "Currently active users")
projects_total = Counter("kazana_projects_total", "Total projects created", ["status"])
assessments_total = Counter(
    "kazana_assessments_total", "Total assessments completed", ["type"]
)
portfolio_entries_total = Counter(
    "kazana_portfolio_entries_total", "Total portfolio entries"
)

# AI metrics
ai_requests_total = Counter(
    "kazana_ai_requests_total", "Total AI requests", ["provider", "model"]
)
ai_request_duration_seconds = Histogram(
    "kazana_ai_request_duration_seconds",
    "AI request duration",
    ["provider", "model"],
)
ai_tokens_total = Counter(
    "kazana_ai_tokens_total", "Total tokens used", ["provider", "model", "type"]
)

# Queue metrics
queue_size_gauge = Gauge("kazana_queue_size", "Current queue size", ["queue"])
queue_processing_duration_seconds = Histogram(
    "kazana_queue_processing_duration_seconds",
    "Task processing duration",
    ["queue", "task"],
)

# Database metrics
db_connection_pool_size = Gauge(
    "kazana_db_connection_pool_size", "Database connection pool size", ["database"]
)
db_query_duration_seconds = Histogram(
    "kazana_db_query_duration_seconds",
    "Database query duration",
    ["database", "operation"],
)


def get_metrics():
    return generate_latest()