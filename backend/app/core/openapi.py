from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi


def setup_openapi(app: FastAPI) -> None:
    """Attach a custom OpenAPI generator that declares a global Bearer JWT scheme."""

    def custom_openapi() -> dict:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
        )

        schema.setdefault("components", {}).setdefault("securitySchemes", {})["BearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Application JWT issued by POST /api/v1/auth/exchange.",
        }

        # Apply Bearer auth globally except for the public auth endpoints.
        public_paths = {
            "/api/v1/auth/exchange",
            "/api/v1/auth/refresh",
            "/health",
        }
        for path, methods in schema.get("paths", {}).items():
            if path in public_paths:
                continue
            for operation in methods.values():
                if isinstance(operation, dict):
                    operation.setdefault("security", [{"BearerAuth": []}])

        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
