from fastapi import APIRouter
import httpx

from app.config import settings

router = APIRouter()


async def check_service(url: str, timeout: float = 5.0) -> dict:
    """Check if a service is reachable and return status."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            return {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "status_code": response.status_code,
            }
    except httpx.ConnectError:
        return {"status": "unreachable", "error": "Connection refused"}
    except httpx.TimeoutException:
        return {"status": "unreachable", "error": "Timeout"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


@router.get("/health")
async def health_check():
    """Check health of all external services."""
    ollama = await check_service(f"{settings.ollama_url}/api/tags")
    comfyui = await check_service(f"{settings.comfyui_url}/system_stats")
    n8n = await check_service(f"{settings.n8n_url}/healthz")

    services = {
        "ollama": ollama,
        "comfyui": comfyui,
        "n8n": n8n,
    }

    all_healthy = all(s["status"] == "healthy" for s in services.values())

    return {
        "status": "healthy" if all_healthy else "degraded",
        "services": services,
    }
