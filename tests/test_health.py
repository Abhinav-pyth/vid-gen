import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.mark.asyncio
async def test_root():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")
    assert response.status_code == 200
    assert "Hindi Animated Video Generator" in response.text


@pytest.mark.asyncio
async def test_health_endpoint_returns_services():
    """Health endpoint returns status for all 3 services (they may be unreachable in test)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert "services" in data
    assert "ollama" in data["services"]
    assert "comfyui" in data["services"]
    assert "n8n" in data["services"]
    # In test env, services are unreachable
    assert data["status"] == "degraded"
    for svc in data["services"].values():
        assert "status" in svc
