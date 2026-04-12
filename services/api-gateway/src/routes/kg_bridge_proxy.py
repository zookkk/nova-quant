"""
KG Bridge Service Reverse Proxy
 forwards /api/kg-bridge/* requests to the kg-bridge service
"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
import httpx
import json

from ..config import settings

router = APIRouter()

KG_BRIDGE_BASE = settings.KG_BRIDGE_URL.rstrip("/")


@router.api_route("/kg-bridge/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_kg_bridge(request: Request, path: str):
    """Reverse proxy all /api/kg-bridge/* requests to the kg-bridge service."""
    url = f"{KG_BRIDGE_BASE}/{path}"

    # Forward query parameters
    params = dict(request.query_params)

    # Forward body for POST/PUT/PATCH
    body = None
    if request.method in ("POST", "PUT", "PATCH"):
        try:
            body = await request.body()
            if body:
                # Validate JSON
                json.loads(body)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=request.method,
                url=url,
                params=params,
                content=body,
                headers={
                    "Content-Type": request.headers.get("Content-Type", "application/json"),
                },
                timeout=60.0,
            )

            # Return response with appropriate content type
            content_type = response.headers.get("content-type", "application/json")
            if "text/event-stream" in content_type:
                return StreamingResponse(
                    iter(response.iter_bytes(chunk_size=1024)),
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=content_type,
                )
            else:
                return JSONResponse(
                    content=response.json(),
                    status_code=response.status_code,
                )

        except httpx.ConnectError as e:
            raise HTTPException(
                status_code=503,
                detail=f"KG Bridge service unavailable: {str(e)}"
            )
        except httpx.TimeoutException as e:
            raise HTTPException(
                status_code=504,
                detail=f"KG Bridge service timeout: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"Error forwarding to KG Bridge: {str(e)}"
            )
