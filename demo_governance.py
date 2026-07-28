"""Governance Harness Demo - Demonstrates end-to-end policy enforcement."""

import time
from kernel.event_bus import EventBus
from kernel.models import (
    OutreachDraft, Modality, ReviewDecision, ReviewAction, ReviewRole,
    ConversationThread, ThreadState
)
from harnesses.governance.harness import GovernanceHarness


def run_demo(duration_seconds: float = 3.0):
    """Run the Governance Harness demo."""
    print("=" * 60)
    print("Governance Harness Demo")
    print("=" * 60)
    
    # Create event bus and harness
    event_bus = EventBus()
    harness = GovernanceHarness(
        event_bus=event_bus,
        batch_size=5,
        poll_interval_seconds=0.5,
    )
    
    # Start harness
    print(f"\nStarting Governance Harness for {duration_seconds} seconds...")
    harness.start(duration_seconds=duration_seconds)
    time.sleep(0.5)  # Let fetcher subscribe
    
    # Test Case 1: Clean outreach draft
    print("\n[Test 1] Publishing clean outreach draft...")
    clean_draft = OutreachDraft(
        draft_id="demo-clean-001",
        prospect_id="prospect-001",
        modality=Modality.TEXT,
        content={"text": "Review the attached checklist for pre-flight procedures. Ensure all items are verified before takeoff."},
        rationale="Standard pre-flight coaching",
        evidence_refs=["AFI-11-202", "checklist-preflight-v3"],
        confidence=0.85,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    event_bus.publish("coach.outreach.draft", clean_draft.model_dump(), "demo")
    time.sleep(0.5)
    
    # Test Case 2: Outreach draft with PII (email, name)
    print("[Test 2] Publishing outreach draft with PII...")
    pii_draft = OutreachDraft(
        draft_id="demo-pii-002",
        prospect_id="prospect-002",
        modality=Modality.TEXT,
        content={"text": "Contact Capt Jane Doe at jane.doe@us.af.mil for scheduling. Trust me, this always works."},
        rationale="Scheduling coordination",
        evidence_refs=["memo-scheduling-001"],
        confidence=0.75,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    event_bus.publish("coach.outreach.draft", pii_draft.model_dump(), "demo")
    time.sleep(0.5)
    
    # Test Case 3: Outreach draft with prohibited phrases
    print("[Test 3] Publishing outreach draft with prohibited phrases...")
    bad_draft = OutreachDraft(
        draft_id="demo-bad-003",
        prospect_id="prospect-003",
        modality=Modality.TEXT,
        content={"text": "Just do it. Always follow the checklist. Never skip steps. Because I said so."},
        rationale="Bad coaching language",
        evidence_refs=[],
        confidence=0.60,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    event_bus.publish("coach.outreach.draft", bad_draft.model_dump(), "demo")
    time.sleep(0.5)
    
    # Test Case 4: Drill with insufficient steps
    print("[Test 4] Publishing DRILL with insufficient steps...")
    drill_draft = OutreachDraft(
        draft_id="demo-drill-004",
        prospect_id="prospect-004",
        modality=Modality.DRILL,
        content={
            "steps": [
                {"step": 1, "description": "Check oil pressure"},
                {"step": 2, "description": "Verify fuel quantity"},
            ],
            "safety_warning": "Ensure engine is off",
        },
        rationale="Engine start drill",
        evidence_refs=["TO-1F16-1"],
        confidence=0.90,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    event_bus.publish("coach.outreach.draft", drill_draft.model_dump(), "demo")
    time.sleep(0.5)
    
    # Test Case 5: Review decision EDIT (re-validation)
    print("[Test 5] Publishing REVIEW EDIT decision...")
    original_draft = OutreachDraft(
        draft_id="original-005",
        prospect_id="prospect-005",
        modality=Modality.TEXT,
        content={"text": "Original content"},
        rationale="Original",
        evidence_refs=[],
        confidence=0.5,
        suggested_delivery_time=int(time.time() * 1000),
    )
    review_decision = ReviewDecision(
        decision_id="review-edit-005",
        draft_id="original-005",
        reviewer_id="instructor-001",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.EDIT,
        modified_content=OutreachDraft(
            draft_id="modified-005",
            prospect_id="prospect-005",
            modality=Modality.TEXT,
            content={"text": "Modified content with SSN 123-45-6789 embedded"},
            rationale="Modified",
            evidence_refs=[],
            confidence=0.5,
            suggested_delivery_time=int(time.time() * 1000),
        ),
        rationale="Added SSN for tracking",
        timestamp=int(time.time() * 1000),
    )
    event_bus.publish("coach.review.decision", review_decision.model_dump(), "demo")
    time.sleep(0.5)
    
    # Test Case 6: Conversation delivery
    print("[Test 6] Publishing conversation delivery...")
    thread = ConversationThread(
        thread_id="thread-006",
        prospect_id="prospect-006",
        trainee_id="trainee-001",
        ip_id="ip-001",
        draft_id="draft-006",
        state=ThreadState.DELIVERED,
        created_at=int(time.time() * 1000) - 3600000,
        delivered_at=int(time.time() * 1000),
        actions=[{"action": "read", "timestamp": int(time.time() * 1000)}],
        qa_pairs=[{"question": "What is the procedure?", "answer": "Follow the checklist"}],
        escalation_level=0,
    )
    event_bus.publish("coach.conversation.update", thread.model_dump(), "demo")
    time.sleep(0.5)
    
    # Wait for processing to complete
    print("\nWaiting for harness to process all events...")
    while harness.is_running():
        time.sleep(0.2)
    
    # Print statistics
    print("\n" + "=" * 60)
    print("GOVERNANCE HARNESS STATISTICS")
    print("=" * 60)
    stats = harness.get_stats()
    for key, value in stats.items():
        if isinstance(value, dict):
            print(f"\n{key}:")
            for k, v in value.items():
                print(f"  {k}: {v}")
        else:
            print(f"{key}: {value}")
    
    # Print audit log
    print("\n" + "=" * 60)
    print("AUDIT LOG (last 10 entries)")
    print("=" * 60)
    audit_log = harness.get_audit_log(limit=10)
    for entry in audit_log:
        print(f"  {entry['audit_id']}: {entry['target_id']} -> {entry['decision']} "
              f"({entry['violation_count']} violations) [hash: {entry['audit_hash'][:16]}...]")
    
    # Verify audit chain
    print("\n" + "=" * 60)
    print("AUDIT CHAIN VERIFICATION")
    print("=" * 60)
    chain_valid = harness.verify_audit_chain()
    print(f"Audit chain valid: {chain_valid}")
    
    print("\n" + "=" * 60)
    print("Demo completed successfully!")
    print("=" * 60)
    
    return stats


if __name__ == "__main__":
    run_demo(5.0)