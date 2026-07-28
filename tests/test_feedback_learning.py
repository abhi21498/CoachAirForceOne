"""
Unit tests for the Feedback/Learning Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.feedback_learning.collector import FeedbackCollector
from harnesses.feedback_learning.reward import RewardCalculator
from harnesses.feedback_learning.aggregator import Aggregator
from harnesses.feedback_learning.publisher import LearningEventPublisher
from harnesses.feedback_learning.harness import FeedbackLearningHarness
from kernel.models import UpdateType, ThreadClosedEvent, ThreadState


def test_collector_fetch_batch():
    collector = FeedbackCollector(batch_size=5)
    batch = collector.fetch_batch()
    assert len(batch) == 5
    thread_closed, outcome = batch[0]
    # Check types
    assert isinstance(thread_closed, ThreadClosedEvent)
    assert isinstance(thread_closed.thread_id, str)
    assert isinstance(outcome, dict)
    assert "sortie_score" in outcome


def test_reward_calculator():
    calc = RewardCalculator()
    # Mock a ThreadClosedEvent
    thread_closed = ThreadClosedEvent(
        thread_id="t1",
        prospect_id="p1",
        trainee_id="tr1",
        actions=[],
        qa_pairs=[],
        final_state=ThreadState.COMPLETED,
        timestamp=int(time.time() * 1000),
    )
    outcome = {
        "sortie_score": 85.0,
        "safety_events": 0,
        "instructor_rating": 4.0,
        "self_assessment": 3.5,
        "timestamp": int(time.time() * 1000),
    }
    reward, components = calc.compute_reward(thread_closed, outcome)
    # reward should be a float
    assert isinstance(reward, float)
    # components dict
    assert isinstance(components, dict)
    assert "sortie_score_delta" in components


def test_aggregator():
    agg = Aggregator()
    agg.add(1.0, {"dim": "A"})
    agg.add(2.0, {"dim": "A"})
    stats = agg.get_stats({"dim": "A"})
    assert stats["count"] == 2
    assert abs(stats["mean"] - 1.5) < 0.001
    assert stats["stdev"] > 0
    # Different dimension
    agg.add(10.0, {"dim": "B"})
    stats_b = agg.get_stats({"dim": "B"})
    assert stats_b["count"] == 1
    assert stats_b["mean"] == 10.0


def test_publisher_publish():
    # Mock EventBus in the publisher module
    with patch("harnesses.feedback_learning.publisher.EventBus") as mock_bus_class:
        mock_bus = Mock()
        mock_bus_class.return_value = mock_bus
        publisher = LearningEventPublisher()
        event_id = publisher.publish_none(
            thread_id="t1",
            prospect_id="p1",
            focus_area="FA",
            reward=0.5,
            reward_components={},
        )
        assert isinstance(event_id, str)
        # Verify publish was called
        mock_bus.publish.assert_called_once()
        args, kwargs = mock_bus.publish.call_args
        assert args[0] == "coach.learning.event"
        # The second argument should be a LearningEvent instance
        from kernel.models import LearningEvent
        assert isinstance(args[1], LearningEvent)


def test_harness_start_stop():
    harness = FeedbackLearningHarness(batch_size=2, eval_interval_seconds=0.5)
    # Start for a short duration
    harness.start(duration_seconds=2.0)
    # Give it a moment to run
    time.sleep(2.5)
    # Should have stopped automatically after duration
    assert not harness._thread.is_alive()
    # Ensure stop can be called again without error
    harness.stop()


def test_harness_evaluates_trigger(monkeypatch):
    # We'll test that when reward is high, a PUBLISH with PROMPT_VERSION occurs
    harness = FeedbackLearningHarness(batch_size=8, eval_interval_seconds=0.1, reward_threshold=0.1)
    # Monkey-patch the collector to return high-reward outcomes
    def mock_fetch_batch():
        thread_closed = ThreadClosedEvent(
            thread_id="t1",
            prospect_id="p1",
            trainee_id="tr1",
            actions=[],
            qa_pairs=[],
            final_state=ThreadState.COMPLETED,
            timestamp=int(time.time() * 1000),
        )
        outcome = {
            "sortie_score": 95.0,  # high
            "safety_events": 0,
            "instructor_rating": 5.0,
            "self_assessment": 4.0,
            "timestamp": int(time.time() * 1000),
        }
        return [(thread_closed, outcome)]

    monkeypatch.setattr(harness.collector, "fetch_batch", mock_fetch_batch)
    # Mock publisher to capture calls
    published = []

    def capture_publish(*args, **kwargs):
        # args[0] is topic, args[1] is event
        published.append((args, kwargs))
        return "event-id"

    # We need to patch the publish method of the publisher instance
    monkeypatch.setattr(harness.publisher, "publish", capture_publish)
    monkeypatch.setattr(harness.publisher, "publish_none", capture_publish)

    # Run harness for a short time
    harness.start(duration_seconds=3.0)
    # Wait for thread to finish
    while harness._thread and harness._thread.is_alive():
        time.sleep(0.1)
    # Check that at least one publish was called
    assert len(published) > 0
    # Optionally inspect the event to see triggered_update
    # For simplicity, we just ensure something was published