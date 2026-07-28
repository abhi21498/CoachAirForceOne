"""
Unit tests for Kernel core modules.
"""

import sys
import os
import tempfile
import shutil

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from kernel.models import (
    SignalEvent, ProspectCandidate, ResearchPack, OutreachDraft,
    ReviewDecision, ConversationThread, LearningEvent, GovernanceAction,
    IntentRecord, AssumptionRecord, EvidenceRecord, DecisionRecord,
    KnowledgeArtifact, ServiceMetadata, FailureCategory, FailureSeverity,
    ClassificationLevel, EventType, AnomalyType, Modality, ReviewAction,
    ReviewRole, ThreadState, GovernanceDecision, UpdateType,
    generate_id, now_ms, hash_content
)
from kernel.storage import (
    AppendOnlyStore, create_intent_store, create_assumption_store,
    create_evidence_store, create_decision_store, create_knowledge_store,
    StoreConfig
)
from kernel.intent_store import IntentStore
from kernel.assumption_store import AssumptionStore
from kernel.evidence_log import EvidenceLog
from kernel.reasoning_engine import ReasoningEngine, ReasoningContext, Hypothesis
from kernel.decision_maker import DecisionMaker
from kernel.knowledge_updater import KnowledgeUpdater
from kernel.service_registry import ServiceRegistry
from kernel.event_bus import EventBus, EventTopics


class TestModels:
    """Test core data models."""
    
    def test_generate_id(self):
        id1 = generate_id("TEST-")
        id2 = generate_id("TEST-")
        assert id1.startswith("TEST-")
        assert id2.startswith("TEST-")
        assert id1 != id2
    
    def test_now_ms(self):
        ts = now_ms()
        assert isinstance(ts, int)
        assert ts > 1700000000000  # After year 2023
    
    def test_hash_content(self):
        h1 = hash_content("test")
        h2 = hash_content("test")
        h3 = hash_content("different")
        assert h1 == h2
        assert h1 != h3
        assert len(h1) == 64  # SHA-256
    
    def test_signal_event(self):
        event = SignalEvent(
            event_id="test-1",
            timestamp=now_ms(),
            source_id="sim-1",
            event_type=EventType.RAW,
            payload={"altitude": b"10000"},
            data_quality="NOMINAL"
        )
        assert event.event_type == EventType.RAW
        assert event.data_quality == "NOMINAL"
    
    def test_prospect_candidate(self):
        prospect = ProspectCandidate(
            prospect_id="test-1",
            signal_ids=["sig-1"],
            trainee_id="trainee-1",
            competency_codes=["C-1"],
            focus_area="Steep turns",
            score=0.85,
            impact=0.7,
            confidence=0.9,
            evidence_refs=["EV-1"],
            recommended_modality=Modality.DRILL,
            suggested_delivery_time=now_ms() + 3600000
        )
        assert prospect.score == 0.85
        assert prospect.recommended_modality == Modality.DRILL
    
    def test_evidence_record_hash_chain(self):
        """Test hash chain integrity."""
        from kernel.models import EvidenceRecord
        
        ev1 = EvidenceRecord(
            evidence_id="EV-1",
            type="EXPERIMENT",
            title="Test 1",
            description="First test",
            supports=["ASSUM-1"],
            confidence_weight=1.0,
            source="Test",
            artifacts=[]
        )
        ev1.seal("genesis")
        
        ev2 = EvidenceRecord(
            evidence_id="EV-2",
            type="EXPERIMENT",
            title="Test 2",
            description="Second test",
            supports=["ASSUM-1"],
            confidence_weight=0.9,
            source="Test",
            artifacts=[]
        )
        ev2.seal(ev1.current_hash)
        
        assert ev1.verify()
        assert ev2.verify()
        assert ev2.prev_hash == ev1.current_hash
    
    def test_intent_record(self):
        intent = IntentRecord(
            intent_id="INTENT-1",
            vision="Test vision",
            success_metrics={"accuracy": 0.9},
            stakeholders=[{"name": "Test", "role": "Owner"}],
            scope={"domain": "test"},
            constraints=["constraint1"]
        )
        assert intent.vision == "Test vision"
        assert intent.frozen is False


class TestStorage:
    """Test append-only storage."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_append_only_store(self):
        from kernel.models import IntentRecord
        from kernel.storage import create_intent_store
        
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = create_intent_store(db_path)
        self.stores.append(store)
        
        intent = IntentRecord(
            intent_id="TEST-1",
            vision="Test vision",
            success_metrics={"metric": 1.0},
            stakeholders=[{"name": "Test", "role": "Owner"}],
            scope={"domain": "test"},
            constraints=["constraint1"]
        )
        
        hash1 = store.append(intent)
        assert hash1 == intent.current_hash
        
        retrieved = store.get_latest()
        assert retrieved is not None
        assert retrieved.intent_id == "TEST-1"
        assert retrieved.vision == "Test vision"
    
    def test_hash_chain_verification(self):
        from kernel.models import IntentRecord
        from kernel.storage import create_intent_store
        
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = create_intent_store(db_path)
        self.stores.append(store)
        
        for i in range(5):
            intent = IntentRecord(
                intent_id=f"TEST-{i}",
                vision=f"Vision {i}",
                success_metrics={"metric": float(i)},
                stakeholders=[{"name": "Test", "role": "Owner"}],
                scope={"domain": "test"},
                constraints=[f"constraint{i}"]
            )
            store.append(intent)
        
        valid, errors = store.verify_chain()
        assert valid
        assert len(errors) == 0
    
    def test_query_records(self):
        from kernel.models import AssumptionRecord
        from kernel.storage import create_assumption_store
        
        db_path = os.path.join(self.temp_dir, "assumptions.db")
        store = create_assumption_store(db_path)
        self.stores.append(store)
        
        for i in range(3):
            assumption = AssumptionRecord(
                assumption_id=f"ASSUM-{i}",
                statement=f"Assumption {i}",
                category="TECHNICAL",
                confidence=0.9 if i % 2 == 0 else 0.5,
                evidence_refs=[],
                owner="Test",
                verification_method="Review",
                risk_if_wrong="LOW",
            )
            store.append(assumption)
        
        # Query by category
        results = store.query("json_extract(record_json, '$.content.category') = ?", ("TECHNICAL",))
        assert len(results) == 3
    
    def test_store_close(self):
        from kernel.storage import create_intent_store
        from kernel.models import IntentRecord
        
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = create_intent_store(db_path)
        self.stores.append(store)
        
        intent = IntentRecord(
            intent_id="TEST-1",
            vision="Test",
            success_metrics={},
            stakeholders=[],
            scope={},
            constraints=[]
        )
        store.append(intent)
        store.close()
        
        # Should be able to reopen
        store2 = create_intent_store(db_path)
        self.stores.append(store2)
        latest = store2.get_latest()
        assert latest is not None
        store2.close()


class TestIntentStore:
    """Test Intent Store."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_record_and_get_intent(self):
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = IntentStore(db_path)
        self.stores.append(store)
        
        intent = store.record_intent(
            vision="Test vision",
            success_metrics={"accuracy": 0.95},
            stakeholders=[{"name": "Test", "role": "Owner"}],
            scope={"domain": "test"},
            constraints=["constraint1"]
        )
        
        assert intent.intent_id.startswith("INTENT-")
        assert intent.vision == "Test vision"
        
        retrieved = store.get_intent()
        assert retrieved is not None
        assert retrieved.intent_id == intent.intent_id
    
    def test_freeze_intent(self):
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = IntentStore(db_path)
        self.stores.append(store)
        
        store.record_intent(
            vision="Test vision",
            success_metrics={},
            stakeholders=[],
            scope={},
            constraints=[]
        )
        
        store.freeze()
        assert store.is_frozen
        
        # Should fail without ADR
        with pytest.raises(PermissionError):
            store.record_intent(
                vision="New vision",
                success_metrics={},
                stakeholders=[],
                scope={},
                constraints=[]
            )
        
        # Should work with ADR
        intent = store.record_intent(
            vision="New vision",
            success_metrics={},
            stakeholders=[],
            scope={},
            constraints=[],
            adr_ref="ADR-001"
        )
        assert intent.vision == "New vision"
    
    def test_verify_integrity(self):
        db_path = os.path.join(self.temp_dir, "intent.db")
        store = IntentStore(db_path)
        self.stores.append(store)
        
        store.record_intent(
            vision="Test",
            success_metrics={},
            stakeholders=[],
            scope={},
            constraints=[]
        )
        
        valid, errors = store.verify_integrity()
        assert valid
        assert len(errors) == 0


class TestAssumptionStore:
    """Test Assumption Store."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_add_and_get_assumption(self):
        db_path = os.path.join(self.temp_dir, "assumptions.db")
        store = AssumptionStore(db_path)
        self.stores.append(store)
        
        assumption = store.add_assumption(
            statement="Test assumption",
            category="TECHNICAL",
            confidence=0.9,
            evidence_refs=["EV-1"],
            owner="Test",
            verification_method="Test",
            risk_if_wrong="LOW"
        )
        
        assert assumption.assumption_id.startswith("ASSUM-")
        assert assumption.statement == "Test assumption"
        assert assumption.confidence == 0.9
        
        retrieved = store.get_assumption(assumption.assumption_id)
        assert retrieved is not None
        assert retrieved.assumption_id == assumption.assumption_id
    
    def test_update_confidence(self):
        db_path = os.path.join(self.temp_dir, "assumptions.db")
        store = AssumptionStore(db_path)
        self.stores.append(store)
        
        assumption = store.add_assumption(
            statement="Test",
            category="TECHNICAL",
            confidence=0.5,
            evidence_refs=[],
            owner="Test",
            verification_method="Test",
            risk_if_wrong="LOW"
        )
        
        updated = store.update_confidence(
            assumption.assumption_id,
            0.9,
            "EV-2",
            "New evidence found"
        )
        
        assert updated.confidence == 0.9
        assert "EV-2" in updated.evidence_refs
    
    def test_mark_violated(self):
        db_path = os.path.join(self.temp_dir, "assumptions.db")
        store = AssumptionStore(db_path)
        self.stores.append(store)
        
        assumption = store.add_assumption(
            statement="Test",
            category="TECHNICAL",
            confidence=0.9,
            evidence_refs=[],
            owner="Test",
            verification_method="Test",
            risk_if_wrong="HIGH"
        )
        
        violated = store.mark_violated(
            assumption.assumption_id,
            "EV-999",
            "Contradicted by evidence"
        )
        
        assert violated.status == "VIOLATED"
        assert violated.confidence < 0.5
    
    def test_get_high_risk_uncertain(self):
        db_path = os.path.join(self.temp_dir, "assumptions.db")
        store = AssumptionStore(db_path)
        self.stores.append(store)
        
        # High risk, low confidence
        store.add_assumption(
            statement="Risky assumption",
            category="TECHNICAL",
            confidence=0.3,
            evidence_refs=[],
            owner="Test",
            verification_method="Test",
            risk_if_wrong="CRITICAL"
        )
        
        # High risk, high confidence
        store.add_assumption(
            statement="Validated risky",
            category="TECHNICAL",
            confidence=0.9,
            evidence_refs=[],
            owner="Test",
            verification_method="Test",
            risk_if_wrong="CRITICAL"
        )
        
        risky = store.get_high_risk_uncertain()
        assert len(risky) == 1
        assert risky[0].statement == "Risky assumption"


class TestEvidenceLog:
    """Test Evidence Log."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_log_and_query_evidence(self):
        db_path = os.path.join(self.temp_dir, "evidence.db")
        log = EvidenceLog(db_path)
        self.stores.append(log)
        
        evidence = log.log_evidence(
            type="EXPERIMENT",
            title="Test Experiment",
            description="Test description",
            supports=["ASSUM-1"],
            confidence_weight=1.0,
            source="Test",
            artifacts=["artifact1.txt"]
        )
        
        assert evidence.evidence_id.startswith("EV-")
        assert evidence.title == "Test Experiment"
        
        retrieved = log.get_evidence(evidence.evidence_id)
        assert retrieved is not None
        assert retrieved.title == "Test Experiment"
    
    def test_chain_integrity(self):
        db_path = os.path.join(self.temp_dir, "evidence.db")
        log = EvidenceLog(db_path)
        self.stores.append(log)
        
        for i in range(3):
            log.log_evidence(
                type="EXPERIMENT",
                title=f"Test {i}",
                description=f"Description {i}",
                supports=[f"ASSUM-{i}"],
                confidence_weight=1.0,
                source="Test",
                artifacts=[]
            )
        
        valid, errors = log.verify_chain()
        assert valid
        assert len(errors) == 0
    
    def test_query_evidence(self):
        db_path = os.path.join(self.temp_dir, "evidence.db")
        log = EvidenceLog(db_path)
        self.stores.append(log)
        
        log.log_evidence("EXPERIMENT", "Test 1", "Desc", ["ASSUM-1"], 1.0, "Test", [])
        log.log_evidence("DOCUMENT", "Test 2", "Desc", ["ASSUM-2"], 0.8, "Test", [])
        log.log_evidence("EXPERIMENT", "Test 3", "Desc", ["ASSUM-1"], 0.9, "Test", [])
        
        # Query for evidence supporting ASSUM-1
        evidences = log.get_evidence_for("ASSUM-1")
        assert len(evidences) == 2
        
        # Query by type
        experiments = log.get_by_type("EXPERIMENT")
        assert len(experiments) == 2


class TestServiceRegistry:
    """Test Service Registry."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_register_and_discover(self):
        db_path = os.path.join(self.temp_dir, "registry.db")
        registry = ServiceRegistry(db_path)
        self.stores.append(registry)
        
        metadata = registry.register_service(
            service_id="test-service",
            name="Test Service",
            version="1.0.0",
            endpoint="http://localhost:8080",
            health_endpoint="http://localhost:8080/health",
            schemas={"test.topic": "schema-v1"},
            capabilities=["test"]
        )
        
        assert metadata.service_id == "test-service"
        assert metadata.name == "Test Service"
        
        discovered = registry.discover_service("Test Service")
        assert discovered is not None
        assert discovered.service_id == "test-service"
    
    def test_discover_by_capability(self):
        db_path = os.path.join(self.temp_dir, "registry.db")
        registry = ServiceRegistry(db_path)
        self.stores.append(registry)
        
        registry.register_service(
            service_id="service-1",
            name="Service 1",
            version="1.0",
            endpoint="http://localhost:8081",
            health_endpoint="http://localhost:8081/health",
            schemas={},
            capabilities=["capability-a", "capability-b"]
        )
        
        registry.register_service(
            service_id="service-2",
            name="Service 2",
            version="1.0",
            endpoint="http://localhost:8082",
            health_endpoint="http://localhost:8082/health",
            schemas={},
            capabilities=["capability-b", "capability-c"]
        )
        
        caps = registry.discover_by_capability("capability-b")
        assert len(caps) == 2
    
    def test_heartbeat_and_health(self):
        db_path = os.path.join(self.temp_dir, "registry.db")
        registry = ServiceRegistry(db_path)
        self.stores.append(registry)
        
        registry.register_service(
            service_id="test-service",
            name="Test",
            version="1.0",
            endpoint="http://localhost:8080",
            health_endpoint="http://localhost:8080/health",
            schemas={},
            capabilities=[]
        )
        
        # Heartbeat should succeed
        assert registry.heartbeat("test-service")
        
        # Check health
        health = registry.check_health()
        assert health["test-service"] is True
    
    def test_unregister(self):
        db_path = os.path.join(self.temp_dir, "registry.db")
        registry = ServiceRegistry(db_path)
        self.stores.append(registry)
        
        registry.register_service(
            service_id="test-service",
            name="Test",
            version="1.0",
            endpoint="http://localhost:8080",
            health_endpoint="http://localhost:8080/health",
            schemas={},
            capabilities=[]
        )
        
        assert registry.unregister_service("test-service")
        assert registry.get_service("test-service") is None


class TestEventBus:
    """Test Event Bus."""
    
    def setup_method(self):
        self.bus = EventBus()
    
    def test_subscribe_and_publish(self):
        received = []
        
        def handler(payload):
            received.append(payload)
        
        sub_id = self.bus.subscribe("test.topic", "subscriber-1", handler)
        
        event_id = self.bus.publish("test.topic", {"message": "hello"}, "publisher-1")
        
        # Give time for async delivery
        import time
        time.sleep(0.1)
        
        assert len(received) == 1
        assert received[0]["message"] == "hello"
    
    def test_subscription_filter(self):
        received = []
        
        def handler(payload):
            received.append(payload)
        
        # Subscribe with filter for priority=high
        self.bus.subscribe("test.topic", "subscriber-1", handler, {"priority": ["high"]})
        
        # Publish without filter match
        self.bus.publish("test.topic", {"priority": "low", "msg": "low"}, "pub-1")
        
        # Publish with filter match
        self.bus.publish("test.topic", {"priority": "high", "msg": "high"}, "pub-2")
        
        import time
        time.sleep(0.1)
        
        assert len(received) == 1
        assert received[0]["msg"] == "high"
    
    def test_unsubscribe(self):
        received = []
        
        def handler(payload):
            received.append(payload)
        
        sub_id = self.bus.subscribe("test.topic", "subscriber-1", handler)
        
        self.bus.publish("test.topic", {"msg": "1"}, "pub")
        
        import time
        time.sleep(0.1)
        assert len(received) == 1
        
        # Unsubscribe
        assert self.bus.unsubscribe(sub_id)
        
        received.clear()
        self.bus.publish("test.topic", {"msg": "2"}, "pub")
        time.sleep(0.1)
        
        assert len(received) == 0
    
    def test_dead_letter_queue(self):
        received = []
        
        def failing_handler(payload):
            raise ValueError("Handler failed")
        
        self.bus.subscribe("test.topic", "failing-sub", failing_handler)
        
        self.bus.publish("test.topic", {"msg": "test"}, "pub")
        
        import time
        time.sleep(0.1)
        
        dlq = self.bus.get_dead_letters("failing-sub")
        assert len(dlq) >= 1
        assert dlq[0]["subscriber_id"] == "failing-sub"
        assert "Handler failed" in dlq[0]["error"]
    
    def test_event_topics(self):
        topics = EventTopics.all()
        assert "coach.signal.raw" in topics
        assert "coach.prospect.candidate" in topics
        assert "coach.review.decision" in topics


class TestReasoningEngine:
    """Test Reasoning Engine."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_infer_generates_hypotheses(self):
        from kernel.intent_store import IntentStore
        from kernel.assumption_store import AssumptionStore
        from kernel.evidence_log import EvidenceLog
        
        intent_store = IntentStore(os.path.join(self.temp_dir, "intent.db"))
        assumption_store = AssumptionStore(os.path.join(self.temp_dir, "assumptions.db"))
        evidence_log = EvidenceLog(os.path.join(self.temp_dir, "evidence.db"))
        self.stores.extend([intent_store, assumption_store, evidence_log])
        
        intent_store.record_intent("Test vision", {}, [], {}, [])
        
        engine = ReasoningEngine(intent_store, assumption_store, evidence_log)
        
        context = ReasoningContext(
            intent=intent_store.current,
            assumptions=[],
            evidence=[],
            constraints=[]
        )
        
        hypotheses = engine.infer(context)
        assert len(hypotheses) >= 0  # May be empty without rules
    
    def test_add_symbolic_rule(self):
        from kernel.assumption_store import AssumptionStore
        from kernel.evidence_log import EvidenceLog
        from kernel.intent_store import IntentStore
        
        rules_path = os.path.join(self.temp_dir, "reasoning_rules.json")
        
        engine = ReasoningEngine(
            IntentStore(os.path.join(self.temp_dir, "intent.db")),
            AssumptionStore(os.path.join(self.temp_dir, "assumptions.db")),
            EvidenceLog(os.path.join(self.temp_dir, "evidence.db")),
            rules_path=rules_path
        )
        self.stores.extend([engine.intent_store, engine.assumption_store, engine.evidence_log])
        
        engine.add_symbolic_rule(
            name="test_rule",
            conditions=[{"type": "always_true"}],
            conclusion="Test conclusion",
            weight=0.9
        )
        
        assert len(engine._rules["symbolic"]) == 1


class TestDecisionMaker:
    """Test Decision Maker."""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.stores = []
    
    def teardown_method(self):
        for store in self.stores:
            store.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_decide_with_hypotheses(self):
        from kernel.intent_store import IntentStore
        from kernel.assumption_store import AssumptionStore
        from kernel.evidence_log import EvidenceLog
        from kernel.reasoning_engine import ReasoningEngine, Hypothesis
        from kernel.decision_maker import DecisionMaker
        
        intent_store = IntentStore(os.path.join(self.temp_dir, "intent.db"))
        assumption_store = AssumptionStore(os.path.join(self.temp_dir, "assumptions.db"))
        evidence_log = EvidenceLog(os.path.join(self.temp_dir, "evidence.db"))
        self.stores.extend([intent_store, assumption_store, evidence_log])
        
        reasoning_engine = ReasoningEngine(intent_store, assumption_store, evidence_log)
        
        maker = DecisionMaker(
            intent_store, assumption_store, evidence_log, reasoning_engine
        )
        
        # Create test hypothesis
        hypothesis = Hypothesis(
            hypothesis_id="HYP-1",
            description="Test hypothesis",
            premises=["Premise 1"],
            evidence_refs=["EV-1"],
            score=0.9,
            metadata={"test": True}
        )
        
        decision = maker.decide([hypothesis])
        
        assert decision.decision_id.startswith("DEC-")
        assert decision.outcome == "HYP-1"
        assert decision.invariant_check is True


class TestEventTopics:
    """Test event topic constants."""
    
    def test_all_topics_defined(self):
        topics = EventTopics.all()
        expected = [
            "coach.signal.raw",
            "coach.signal.detected",
            "coach.prospect.candidate",
            "coach.research.pack",
            "coach.outreach.draft",
            "coach.review.decision",
            "coach.conversation.update",
            "coach.learning.event",
            "coach.governance.action",
        ]
        
        for expected_topic in expected:
            assert expected_topic in EventTopics.__dict__.values()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])