"""
Engineering Kernel - Core infrastructure for CoachAirForceOne
Implements the immutable kernel services per HEOS specification.
"""

__version__ = "1.0.0"
__author__ = "CoachAirForceOne Team"

from .intent_store import IntentStore
from .assumption_store import AssumptionStore
from .evidence_log import EvidenceLog
from .reasoning_engine import ReasoningEngine
from .decision_maker import DecisionMaker
from .knowledge_updater import KnowledgeUpdater
from .service_registry import ServiceRegistry
from .event_bus import EventBus
from .failure_intelligence import FailureIntelligenceEngine
from .regression_intelligence import RegressionIntelligenceEngine
from .unknown_discovery import UnknownDiscoveryEngine

__all__ = [
    "IntentStore",
    "AssumptionStore", 
    "EvidenceLog",
    "ReasoningEngine",
    "DecisionMaker",
    "KnowledgeUpdater",
    "ServiceRegistry",
    "EventBus",
    "FailureIntelligenceEngine",
    "RegressionIntelligenceEngine",
    "UnknownDiscoveryEngine",
]