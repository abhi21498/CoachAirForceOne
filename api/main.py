"""
API Facade - FastAPI HTTP endpoint for CoachAirForceOne system.
Provides REST API to trigger polls, view status, and monitor the integrated harness system.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from kernel.event_bus import EventBus
from kernel.service_registry import ServiceRegistry
from harnesses.integration import IntegratedHarnessSystem, create_integrated_system


# Global system instance
_system: Optional[IntegratedHarnessSystem] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - startup and shutdown."""
    global _system
    # Startup
    print("[API] Starting up...")
    try:
        _system = create_integrated_system()
        print("[API] System created, registering services...")
        _system.register_all_services()
        print("[API] Services registered, starting harnesses...")
        _system.start_all()
        print("[API] All harnesses started successfully")
        print(f"[API] System ready: {_system is not None}")
    except Exception as e:
        print(f"[API] Startup error: {e}")
        import traceback
        traceback.print_exc()
    yield
    # Shutdown
    print("[API] Shutting down...")
    if _system:
        _system.stop_all()
    print("[API] Shutdown complete")


app = FastAPI(
    title="CoachAirForceOne API",
    description="REST API for the CoachAirForceOne AI-powered coaching platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Pydantic Models
# =============================================================================

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: int


class SystemStatusResponse(BaseModel):
    """Full system status response."""
    event_bus: Dict[str, Any]
    service_registry: Dict[str, Any]
    harnesses: Dict[str, Any]


class TriggerPollRequest(BaseModel):
    """Request to trigger a harness poll."""
    harness: str = Field(..., description="Harness name to trigger")
    duration_seconds: float = Field(1.0, description="Duration to run the poll")


class TriggerPollResponse(BaseModel):
    """Response from trigger poll."""
    success: bool
    harness: str
    message: str


class EventBusStatsResponse(BaseModel):
    """Event bus statistics."""
    subscriptions: int
    event_log_size: int
    topics: List[str]


class ServiceRegistryResponse(BaseModel):
    """Service registry response."""
    services: List[Dict[str, Any]]
    healthy_count: int
    total_count: int


class PipelineTestResponse(BaseModel):
    """Pipeline test result."""
    test_started: int
    events_published: List[Dict[str, Any]]
    events_received: Dict[str, int]
    pipeline_complete: bool
    errors: List[str]


# =============================================================================
# Helper Functions
# =============================================================================

def get_system() -> IntegratedHarnessSystem:
    """Get the global system instance."""
    if _system is None:
        raise HTTPException(status_code=503, detail="System not initialized")
    return _system


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint."""
    import time
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=int(time.time() * 1000),
    )


@app.get("/status", response_model=SystemStatusResponse, tags=["System"])
async def get_status():
    """Get full system status including all harnesses, event bus, and service registry."""
    system = get_system()
    return SystemStatusResponse(**system.get_system_status())


@app.post("/trigger/{harness_name}", response_model=TriggerPollResponse, tags=["Harnesses"])
async def trigger_harness_poll(
    harness_name: str,
    request: TriggerPollRequest,
    background_tasks: BackgroundTasks,
):
    """
    Trigger a single poll cycle for a specific harness.
    
    Available harnesses:
    - signal_monitor
    - prospect_identification  
    - research
    - outreach_generation
    - human_review
    - conversation_management
    - feedback_learning
    - governance
    """
    system = get_system()
    harnesses = system._harnesses
    
    if harness_name not in harnesses:
        raise HTTPException(
            status_code=404,
            detail=f"Harness '{harness_name}' not found. Available: {list(harnesses.keys())}"
        )
    
    harness = harnesses[harness_name]
    
    if not hasattr(harness, 'start'):
        raise HTTPException(status_code=400, detail=f"Harness '{harness_name}' does not support polling")
    
    # Run in background
    def run_poll():
        harness.start(duration_seconds=request.duration_seconds)
    
    background_tasks.add_task(run_poll)
    
    return TriggerPollResponse(
        success=True,
        harness=harness_name,
        message=f"Started poll for {request.duration_seconds}s"
    )


@app.post("/trigger/all", response_model=Dict[str, TriggerPollResponse], tags=["Harnesses"])
async def trigger_all_polls(
    request: TriggerPollRequest,
    background_tasks: BackgroundTasks,
):
    """Trigger poll for all harnesses simultaneously."""
    system = get_system()
    results = {}
    
    for name, harness in system._harnesses.items():
        if hasattr(harness, 'start'):
            def run_poll(h=harness):
                h.start(duration_seconds=request.duration_seconds)
            background_tasks.add_task(run_poll)
            results[name] = TriggerPollResponse(
                success=True,
                harness=name,
                message=f"Started poll for {request.duration_seconds}s"
            )
        else:
            results[name] = TriggerPollResponse(
                success=False,
                harness=name,
                message="Harness does not support polling"
            )
    
    return results


@app.get("/eventbus/stats", response_model=EventBusStatsResponse, tags=["Event Bus"])
async def get_eventbus_stats():
    """Get event bus statistics."""
    system = get_system()
    topics = system.event_bus.get_all_subscriptions()
    all_topics = list(topics.keys())
    
    return EventBusStatsResponse(
        subscriptions=sum(len(subs) for subs in topics.values()),
        event_log_size=len(system.event_bus.get_event_log()),
        topics=all_topics,
    )


@app.get("/eventbus/log", tags=["Event Bus"])
async def get_eventbus_log(limit: int = 100, since: Optional[int] = None):
    """Get recent event bus log entries."""
    system = get_system()
    events = system.event_bus.get_event_log(since=since, limit=limit)
    
    return {
        "events": [
            {
                "event_id": e.event_id,
                "topic": e.topic,
                "publisher_id": e.publisher_id,
                "timestamp": e.timestamp,
                "schema_version": e.schema_version,
            }
            for e in events
        ],
        "count": len(events),
    }


@app.get("/registry/services", response_model=ServiceRegistryResponse, tags=["Service Registry"])
async def get_services():
    """Get all registered services."""
    system = get_system()
    services = system.service_registry.get_all_services()
    
    return ServiceRegistryResponse(
        services=[
            {
                "service_id": s.service_id,
                "name": s.name,
                "version": s.version,
                "endpoint": s.endpoint,
                "health_endpoint": s.health_endpoint,
                "schemas": s.schemas,
                "capabilities": s.capabilities,
                "status": s.status,
                "registered_at": s.registered_at,
                "last_heartbeat": s.last_heartbeat,
            }
            for s in services
        ],
        healthy_count=len(system.service_registry.get_healthy_services()),
        total_count=len(services),
    )


@app.get("/registry/services/{service_id}", tags=["Service Registry"])
async def get_service(service_id: str):
    """Get a specific service by ID."""
    system = get_system()
    service = system.service_registry.get_service(service_id)
    
    if service is None:
        raise HTTPException(status_code=404, detail=f"Service '{service_id}' not found")
    
    return {
        "service_id": service.service_id,
        "name": service.name,
        "version": service.version,
        "endpoint": service.endpoint,
        "health_endpoint": service.health_endpoint,
        "schemas": service.schemas,
        "capabilities": service.capabilities,
        "status": service.status,
        "registered_at": service.registered_at,
        "last_heartbeat": service.last_heartbeat,
    }


@app.post("/pipeline/test", response_model=PipelineTestResponse, tags=["Testing"])
async def run_pipeline_test():
    """Run end-to-end pipeline integration test."""
    system = create_integrated_system()
    
    # Run the test
    result = system.verify_event_flow(timeout_seconds=10.0)
    
    return PipelineTestResponse(
        test_started=result["test_started"],
        events_published=result["events_published"],
        events_received=result["events_received"],
        pipeline_complete=result["pipeline_complete"],
        errors=result["errors"],
    )


@app.get("/harnesses", tags=["Harnesses"])
async def list_harnesses():
    """List all available harnesses and their capabilities."""
    system = get_system()
    
    return {
        "harnesses": {
            name: {
                "running": getattr(h, '_running', False),
                "has_poll": hasattr(h, 'start'),
            }
            for name, h in system._harnesses.items()
        },
        "count": len(system._harnesses),
    }


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)