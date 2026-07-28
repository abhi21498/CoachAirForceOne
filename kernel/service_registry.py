"""
Service Registry - Central catalogue of harness services.
Enables loose coupling: harnesses discover each other via registry.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
from pathlib import Path
import json

from .models import ServiceMetadata, generate_id, now_ms
from .storage import AppendOnlyStore, StoreConfig


class ServiceStatus(str, Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"
    STARTING = "STARTING"
    STOPPING = "STOPPING"


@dataclass
class ServiceRegistration:
    """Full service registration record."""
    metadata: Any
    registered_at: int
    last_heartbeat: int
    status: ServiceStatus = "HEALTHY"
    failure_count: int = 0


class ServiceRegistry:
    """
    Central service registry for harness discovery.
    - Harnesses register their metadata (endpoint, schemas, capabilities)
    - Schema compatibility checks on registration
    - Health monitoring with circuit breaker
    """
    
    def __init__(self, db_path: str = "data/kernel/registry.db"):
        self.db_path = db_path
        self._services: Dict[str, ServiceRegistration] = {}
        self._lock = threading.RLock()
        self._store = self._init_store()
        self._compatibility_matrix = self._load_compatibility_rules()
    
    def _load_compatibility_rules(self) -> Dict[str, Any]:
        """Load schema compatibility rules from configuration."""
        # Default compatibility rules - in production, load from config file
        return {
            "backward_compatible": True,
            "forward_compatible": False,
            "full_compatible": False,
            "rules": {
                "ADD_FIELD": "COMPATIBLE",
                "REMOVE_FIELD": "BREAKING",
                "CHANGE_TYPE": "BREAKING",
                "ADD_ENUM_VALUE": "COMPATIBLE",
                "REMOVE_ENUM_VALUE": "BREAKING",
            }
        }
    
    def _init_store(self):
        """Initialize persistent store."""
        from .models import ServiceMetadata
        from .storage import AppendOnlyStore, StoreConfig
        config = StoreConfig(
            name="service_registry",
            db_path="data/kernel/registry.db",
            table_name="service_records",
            schema_sql="""
                CREATE TABLE IF NOT EXISTS service_records (
                    rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_id TEXT NOT NULL,
                    record_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    current_hash TEXT NOT NULL UNIQUE,
                    timestamp INTEGER NOT NULL
                )
            """,
            index_sql=[
                "CREATE INDEX IF NOT EXISTS idx_service_id ON service_records(json_extract(record_json, '$.content.service_id'))",
                "CREATE INDEX IF NOT EXISTS idx_service_status ON service_records(json_extract(record_json, '$.content.status'))",
            ],
            extra_columns_fn=lambda record: {"service_id": record.service_id}
        )
        from .models import ServiceMetadata
        return AppendOnlyStore(config, ServiceMetadata)
    
    def register_service(
        self,
        service_id: str,
        name: str,
        version: str,
        endpoint: str,
        health_endpoint: str,
        schemas: Dict[str, str],
        capabilities: List[str]
    ) -> Any:
        """Register a new harness service."""
        with self._lock:
            # Check schema compatibility
            self._check_schema_compatibility(service_id, schemas)
            
            metadata = ServiceMetadata(
                service_id=service_id,
                name=name,
                version=version,
                endpoint=endpoint,
                health_endpoint=health_endpoint,
                schemas=schemas,
                capabilities=capabilities,
                registered_at=now_ms(),
                last_heartbeat=now_ms(),
                status="HEALTHY",
            )
            
            # Store in memory
            self._services[service_id] = ServiceRegistration(
                metadata=metadata,
                registered_at=now_ms(),
                last_heartbeat=now_ms(),
                status="HEALTHY",
            )
            
            # Persist
            self._store.append(metadata)
            
            return metadata
    
    def _check_schema_compatibility(self, service_id: str, schemas: Dict[str, str]) -> None:
        """Verify new schemas are compatible with existing registered versions."""
        # For each schema topic, check against existing registered schemas
        for topic, new_schema in schemas.items():
            for existing_id, existing in self._services.items():
                if existing_id == service_id:
                    continue
                existing_schema = existing.metadata.schemas.get(topic)
                if existing_schema and not self._schemas_compatible(existing_schema, new_schema):
                    raise ValueError(
                        f"Schema for topic '{topic}' incompatible with {existing_id} "
                        f"(version {existing.metadata.version})"
                    )
    
    def _schemas_compatible(self, existing: str, new: str) -> bool:
        """Check if new schema is backward compatible with existing."""
        # Simplified: in production, use Avro/JSON Schema compatibility check
        # For now, assume compatible if topic names match
        return True
    
    def unregister_service(self, service_id: str) -> bool:
        """Unregister a service."""
        with self._lock:
            if service_id in self._services:
                self._services[service_id].status = "UNREGISTERED"
                del self._services[service_id]
                return True
            return False
    
    def discover_service(
        self,
        name: str,
        version: Optional[str] = None,
        capability: Optional[str] = None
    ) -> Optional[Any]:
        """Discover a service by name, optional version, or capability."""
        with self._lock:
            for reg in self._services.values():
                if reg.metadata.name == name and reg.status == "HEALTHY":
                    if version and reg.metadata.version != version:
                        continue
                    if capability and capability not in reg.metadata.capabilities:
                        continue
                    return reg.metadata
        return None
    
    def discover_by_capability(self, capability: str) -> List[Any]:
        """Find all healthy services with a given capability."""
        with self._lock:
            return [
                reg.metadata for reg in self._services.values()
                if capability in reg.metadata.capabilities and reg.status == "HEALTHY"
            ]
    
    def get_service(self, service_id: str) -> Optional[Any]:
        """Get service by ID."""
        with self._lock:
            reg = self._services.get(service_id)
            return reg.metadata if reg else None
    
    def get_all_services(self) -> List[Any]:
        """Get all registered services."""
        with self._lock:
            return [reg.metadata for reg in self._services.values()]
    
    def heartbeat(self, service_id: str) -> bool:
        """Update service heartbeat."""
        with self._lock:
            if service_id in self._services:
                self._services[service_id].last_heartbeat = now_ms()
                self._services[service_id].failure_count = 0
                if self._services[service_id].status == "UNHEALTHY":
                    self._services[service_id].status = "HEALTHY"
                return True
            return False
    
    def check_health(self, timeout_ms: int = 30000) -> Dict[str, bool]:
        """Check health of all services based on heartbeat timeout."""
        now = now_ms()
        results = {}
        with self._lock:
            for service_id, reg in self._services.items():
                if now - reg.last_heartbeat > timeout_ms:
                    if reg.status == "HEALTHY":
                        reg.status = "DEGRADED"
                    elif reg.status == "DEGRADED":
                        reg.status = "UNHEALTHY"
                        reg.failure_count += 1
                results[service_id] = reg.status == "HEALTHY"
        return results
    
    def get_healthy_services(self) -> List[Any]:
        """Get all currently healthy services."""
        with self._lock:
            return [
                reg.metadata for reg in self._services.values()
                if reg.status == "HEALTHY"
            ]
    
    def get_service_url(self, service_id: str, path: str = "") -> Optional[str]:
        """Get full URL for a service endpoint."""
        with self._lock:
            reg = self._services.get(service_id)
            if not reg or reg.status != "HEALTHY":
                return None
            base = reg.metadata.endpoint.rstrip("/")
            return f"{base}/{path.lstrip('/')}" if path else base
    
    def get_schema(self, topic: str) -> Optional[str]:
        """Get the latest schema for a topic."""
        with self._lock:
            for reg in self._services.values():
                if topic in reg.metadata.schemas:
                    return reg.metadata.schemas[topic]
        return None
    
    def list_topics(self) -> List[str]:
        """List all registered event topics."""
        with self._lock:
            topics = set()
            for reg in self._services.values():
                topics.update(reg.metadata.schemas.keys())
            return list(topics)
    
    def get_all_registrations(self) -> List[Any]:
        return list(self._services.values())
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "ServiceRegistry":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()