"""API Facade tests - uses manual system initialization."""

from __future__ import annotations

import pytest
import httpx
from httpx import ASGITransport

from api.main import app
from harnesses.integration import create_integrated_system


@pytest.fixture
def initialized_system():
    """Create and initialize a system for testing."""
    # Create a fresh system
    system = create_integrated_system()
    system.register_all_services()
    system.start_all()
    
    # Patch the global _system
    import api.main
    api.main._system = system
    
    yield system
    
    # Cleanup
    system.stop_all()
    api.main._system = None


@pytest.fixture
def async_client():
    """Create async test client."""
    transport = ASGITransport(app=app, raise_app_exceptions=True)
    client = httpx.AsyncClient(transport=transport, base_url="http://test")
    yield client
    import asyncio
    asyncio.run(client.aclose())


class TestAPIHealth:
    """Health check endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_health_check(self, async_client):
        """Test /health endpoint returns healthy status."""
        response = await async_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert "timestamp" in data


class TestAPIStatus:
    """System status endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_status_endpoint(self, async_client, initialized_system):
        """Test /status endpoint is accessible."""
        response = await async_client.get("/status")
        assert response.status_code == 200
        data = response.json()
        assert "event_bus" in data
        assert "service_registry" in data
        assert "harnesses" in data


class TestAPIEventBus:
    """Event bus endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_eventbus_stats(self, async_client, initialized_system):
        """Test /eventbus/stats endpoint."""
        response = await async_client.get("/eventbus/stats")
        assert response.status_code == 200
        data = response.json()
        assert "subscriptions" in data
        assert "event_log_size" in data
        assert "topics" in data
        assert isinstance(data["topics"], list)
    
    @pytest.mark.asyncio
    async def test_eventbus_log(self, async_client, initialized_system):
        """Test /eventbus/log endpoint."""
        response = await async_client.get("/eventbus/log?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "count" in data
        assert isinstance(data["events"], list)


class TestAPIServiceRegistry:
    """Service registry endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_get_services(self, async_client, initialized_system):
        """Test /registry/services endpoint."""
        response = await async_client.get("/registry/services")
        assert response.status_code == 200
        data = response.json()
        assert "services" in data
        assert "healthy_count" in data
        assert "total_count" in data
        assert isinstance(data["services"], list)
        # Should have 8 harness services registered
        assert data["total_count"] >= 8
    
    @pytest.mark.asyncio
    async def test_get_service_by_id(self, async_client, initialized_system):
        """Test getting a specific service by ID."""
        response = await async_client.get("/registry/services")
        assert response.status_code == 200
        services = response.json()["services"]
        
        if services:
            service_id = services[0]["service_id"]
            response = await async_client.get(f"/registry/services/{service_id}")
            assert response.status_code == 200
            data = response.json()
            assert data["service_id"] == service_id
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_service(self, async_client, initialized_system):
        """Test getting a non-existent service."""
        response = await async_client.get("/registry/services/nonexistent_service")
        assert response.status_code == 404


class TestAPIHarnesses:
    """Harness management endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_list_harnesses(self, async_client, initialized_system):
        """Test /harnesses endpoint."""
        response = await async_client.get("/harnesses")
        assert response.status_code == 200
        data = response.json()
        assert "harnesses" in data
        assert "count" in data
        assert data["count"] >= 8
        assert "signal_monitor" in data["harnesses"]
    
    @pytest.mark.asyncio
    async def test_trigger_harness_poll(self, async_client, initialized_system):
        """Test triggering a harness poll."""
        response = await async_client.post("/trigger/signal_monitor", json={"harness": "signal_monitor", "duration_seconds": 0.5})
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["harness"] == "signal_monitor"
    
    @pytest.mark.asyncio
    async def test_trigger_nonexistent_harness(self, async_client, initialized_system):
        """Test triggering a non-existent harness."""
        response = await async_client.post("/trigger/nonexistent", json={"harness": "nonexistent", "duration_seconds": 1.0})
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_trigger_all_polls(self, async_client, initialized_system):
        """Test triggering polls for all harnesses."""
        response = await async_client.post("/trigger/all", json={"harness": "all", "duration_seconds": 0.5})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert "signal_monitor" in data


class TestAPIPipeline:
    """Pipeline test endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_pipeline_test(self, async_client, initialized_system):
        """Test running pipeline integration test."""
        response = await async_client.post("/pipeline/test")
        assert response.status_code == 200
        data = response.json()
        assert "test_started" in data
        assert "events_published" in data
        assert "events_received" in data
        assert "pipeline_complete" in data
        assert "errors" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])