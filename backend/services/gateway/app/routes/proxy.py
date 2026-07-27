"""Proxy router for the API gateway.

Routes incoming requests to the appropriate microservice
based on the URL path prefix.
"""

from __future__ import annotations

import httpx
from fastapi import APIRouter, HTTPException, Request, Response, status
from starlette.responses import StreamingResponse

from ..config import get_settings

router = APIRouter()
settings = get_settings()

SERVICE_ROUTES = {
    "/api/v1/auth": settings.AUTH_SERVICE_URL,
    "/api/v1/users": settings.USER_SERVICE_URL,
    "/api/v1/assessments": settings.ASSESSMENT_SERVICE_URL,
    "/api/v1/learning": settings.LEARNING_SERVICE_URL,
    "/api/v1/ai": settings.AI_SERVICE_URL,
    "/api/v1/recommendations": settings.RECOMMENDATION_SERVICE_URL,
    "/api/v1/notifications": settings.NOTIFICATION_SERVICE_URL,
    "/api/v1/messages": settings.MESSAGING_SERVICE_URL,
    "/api/v1/payments": settings.PAYMENT_SERVICE_URL,
    "/api/v1/portfolio": settings.PORTFOLIO_SERVICE_URL,
    "/api/v1/analytics": settings.ANALYTICS_SERVICE_URL,
    "/api/v1/recruitment": settings.RECRUITMENT_SERVICE_URL,
    "/api/v1/search": settings.SEARCH_SERVICE_URL,
}


def _get_service_url(path: str) -> tuple[str, str]:
    """Find the target service URL for the given request path."""
    for prefix, service_url in SERVICE_ROUTES.items():
        if path.startswith(prefix):
            remaining_path = path[len(prefix):] or "/"
            return f"{service_url}{remaining_path}", prefix
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No service found for path: {path}",
    )


async def _proxy_request(request: Request, path: str) -> Response:
    """Forward the request to the target service and return the response."""
    target_url, _ = _get_service_url(path)
    client = request.app.state.http_client

    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)

    try:
        response = await client.request(
            method=request.method,
            url=target_url,
            content=body,
            headers=headers,
            params=request.query_params,
        )
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers),
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Service unavailable: {str(e)}",
        )


@router.api_route("/api/v1/{service_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy_all(request: Request, service_path: str) -> Response:
    """Catch-all proxy route for all API requests."""
    full_path = f"/api/v1/{service_path}"
    return await _proxy_request(request, full_path)


@router.api_route("/health", methods=["GET"])
async def health():
    return {"status": "healthy", "service": "gateway"}