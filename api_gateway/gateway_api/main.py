"""Punto de entrada del API Gateway en FastAPI."""

from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
import httpx

from gateway_api.config import Settings, get_settings

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}


def _filter_headers(headers: httpx.Headers | dict[str, str]) -> dict[str, str]:
    return {
        k: v for k, v in headers.items() if k.lower() not in HOP_BY_HOP_HEADERS
    }


async def _forward_request(
    client: httpx.AsyncClient,
    target_base_url: str,
    request: Request,
    subpath: str = "",
) -> Response:
    """Reenvía la petición HTTP al microservicio correspondiente"""
    base = target_base_url.rstrip("/")
    path_suffix = f"/{subpath}" if subpath else ""
    prefix = request.scope.get("route_prefix", "")
    target_url = f"{base}{prefix}{path_suffix}"

    body = await request.body()
    try:
        upstream_resp = await client.request(
            method=request.method,
            url=target_url,
            params=request.query_params,
            content=body if body else None,
            headers=_filter_headers(dict(request.headers)),
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Microservicio no disponible temporalmente: {exc}",
        ) from exc

    return Response(
        content=upstream_resp.content,
        status_code=upstream_resp.status_code,
        headers=_filter_headers(upstream_resp.headers),
        media_type=upstream_resp.headers.get("content-type"),
    )


def create_app(
    settings: Optional[Settings] = None,
    http_client: Optional[httpx.AsyncClient] = None,
) -> FastAPI:
    """Aplicación FastAPI del API Gateway"""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        owns_client = http_client is None
        client = http_client or httpx.AsyncClient(
            timeout=cfg.request_timeout_seconds
        )
        application.state.http_client = client
        try:
            yield
        finally:
            if owns_client:
                await client.aclose()

    application = FastAPI(
        title=cfg.service_name,
        version=cfg.service_version,
        description=(
            "Punto de entrada único que enruta peticiones hacia los microservicios "
            "de Estudiantes y Cursos."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health", tags=["Salud"])
    async def health_check(request: Request) -> dict:
        """Consulta el estado del API Gateway y de ambos microservicios."""
        client: httpx.AsyncClient = request.app.state.http_client
        services = {
            "estudiantes": cfg.estudiantes_service_url.rstrip("/"),
            "cursos": cfg.cursos_service_url.rstrip("/"),
        }
        statuses: dict[str, str] = {}
        for name, base_url in services.items():
            try:
                resp = await client.get(f"{base_url}/health")
                statuses[name] = "ok" if resp.status_code == 200 else "error"
            except httpx.RequestError:
                statuses[name] = "unreachable"

        overall = "ok" if all(s == "ok" for s in statuses.values()) else "degraded"
        return {
            "status": overall,
            "service": "api-gateway",
            "downstream": statuses,
        }

    @application.api_route(
        "/api/v1/estudiantes",
        methods=["GET", "POST"],
        tags=["Estudiantes (Proxy)"],
    )
    @application.api_route(
        "/api/v1/estudiantes/{subpath:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        tags=["Estudiantes (Proxy)"],
    )
    async def proxy_estudiantes(request: Request, subpath: str = "") -> Response:
        request.scope["route_prefix"] = "/api/v1/estudiantes"
        return await _forward_request(
            request.app.state.http_client,
            cfg.estudiantes_service_url,
            request,
            subpath,
        )

    @application.api_route(
        "/api/v1/cursos",
        methods=["GET", "POST"],
        tags=["Cursos (Proxy)"],
    )
    @application.api_route(
        "/api/v1/cursos/{subpath:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        tags=["Cursos (Proxy)"],
    )
    async def proxy_cursos(request: Request, subpath: str = "") -> Response:
        request.scope["route_prefix"] = "/api/v1/cursos"
        return await _forward_request(
            request.app.state.http_client,
            cfg.cursos_service_url,
            request,
            subpath,
        )

    return application


app = create_app()
