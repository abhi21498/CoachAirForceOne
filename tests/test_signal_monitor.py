"""
Tests for the Signal Monitoring Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.signal_monitor.fetcher import SignalFetcher, RawSignal
from harnesses.signal_monitor.filter import SignalFilter
from harnesses.signal_monitor.scorer import SignalScorer
from harnesses.signal_monitor.publisher import SignalPublisher
from harnesses.signal_monitor.harness import SignalMonitorHarness
from kernel.models import SignalEvent, EventType, AnomalyType, DataQuality


def test_fetcher_initialization():
    """Test that the fetcher initializes with default sources."""
    f = SignalFetcher()
    assert len(f.sources) == 3
    assert f.sources[0]["id"] == "sim_001"


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of raw signals."""
    f = SignalFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for signal in batch:
        assert isinstance(signal, RawSignal)
        assert hasattr(signal, 'timestamp')
        assert hasattr(signal, 'source_id')
        assert hasattr(signal, 'metric_name')
        assert hasattr(signal, 'value')


def test_filter_initialization():
    """Test that the filter initializes with default parameters."""
    f = SignalFilter()
    assert f.window_size == 50
    assert f.anomaly_threshold == 2.5


def test_filter_process_nominal_signal():
    """Test that a nominal signal produces a RAW event."""
    f = SignalFilter()
    # Create a raw signal with a value that should be nominal
    raw = RawSignal(
        timestamp=time.time(),
        source_id="sim_001",
        metric_name="altitude",
        value=30000.0,  # base value
        metadata={}
    )
    event = None
    # We need to build up history first
    for _ in range(10):
        event = f.filter_raw_signal(raw)
        if event is not None:
            break
    assert event is not None
    assert isinstance(event, SignalEvent)
    assert event.event_type == EventType.RAW
    assert event.data_quality == DataQuality.NOMINAL
    # Check that payload contains the expected keys and that values are bytes
    assert "metric_name" in event.payload
    assert "raw_value" in event.payload
    assert "units" in event.payload
    # Decode the bytes to verify content
    assert event.payload["metric_name"].decode('utf-8') == "altitude"
    # The raw_value should be the string representation of the float
    assert float(event.payload["raw_value"].decode('utf-8')) == 30000.0
    assert event.payload["units"].decode('utf-8') == "feet"


def test_filter_process_anomalous_signal():
    """Test that an anomalous signal produces an ANOMALY event."""
    f = SignalFilter()
    # First, populate history with normal values
    normal = RawSignal(
        timestamp=time.time(),
        source_id="sim_001",
        metric_name="altitude",
        value=30000.0,
        metadata={}
    )
    for _ in range(10):
        f.filter_raw_signal(normal)

    # Now inject an anomaly
    anomaly = RawSignal(
        timestamp=time.time(),
        source_id="sim_001",
        metric_name="altitude",
        value=35000.0,  # significantly higher
        metadata={}
    )
    event = f.filter_raw_signal(anomaly)
    assert event is not None
    assert event.event_type == EventType.ANOMALY
    assert event.anomaly_type is not None
    assert event.severity is not None and event.severity > 0
    assert event.data_quality == DataQuality.DEGRADED
    # Check payload
    assert "metric_name" in event.payload
    assert "raw_value" in event.payload
    assert "units" in event.payload
    assert event.payload["metric_name"].decode('utf-8') == "altitude"
    assert float(event.payload["raw_value"].decode('utf-8')) == 35000.0
    assert event.payload["units"].decode('utf-8') == "feet"


def test_scorer_initialization():
    """Test that the scorer initializes with default weights."""
    s = SignalScorer()
    assert s.weights["severity"] == 0.5
    assert s.weights["data_quality"] == 0.2
    assert s.weights["source_criticality"] == 0.3


def test_scorer_score_event():
    """Test that the scorer adds a score to the event payload."""
    s = SignalScorer()
    # Create a sample event
    event = SignalEvent(
        timestamp=1234567890,
        source_id="sim_001",
        event_type=EventType.ANOMALY,
        anomaly_type=AnomalyType.EXCEEDANCE,
        severity=3.0,
        payload={},
        evidence_refs=[],
        data_quality=DataQuality.NOMINAL
    )
    scored = s.score_event(event)
    # The scorer should have added score and score components to the payload
    assert "score" in scored.payload
    assert "score_components_severity" in scored.payload
    assert "score_components_quality" in scored.payload
    assert "score_components_source" in scored.payload
    # Decode the score (it's a string representation of a float)
    score_str = scored.payload["score"].decode('utf-8')
    score = float(score_str)
    assert isinstance(score, (int, float))
    assert 0 <= score <= 100
    # Check the components
    sev_str = scored.payload["score_components_severity"].decode('utf-8')
    qual_str = scored.payload["score_components_quality"].decode('utf-8')
    src_str = scored.payload["score_components_source"].decode('utf-8')
    # They should be numeric strings
    float(sev_str)
    float(qual_str)
    float(src_str)


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = SignalPublisher()
    assert p.event_bus is not None
    assert p.publisher_id == "signal_monitor_harness"


def test_publisher_publish():
    """Test that the publisher can publish an event."""
    p = SignalPublisher()
    event = SignalEvent(
        timestamp=1234567890,
        source_id="test_source",
        event_type=EventType.RAW,
        payload={}
    )
    event_id = p.publish(event)
    assert isinstance(event_id, str)
    assert event_id.startswith("evt-")
    stats = p.get_stats()
    assert stats["published"] == 1


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = SignalMonitorHarness()
    assert isinstance(h.fetcher, SignalFetcher)
    assert isinstance(h.filter_, SignalFilter)
    assert isinstance(h.scorer, SignalScorer)
    assert isinstance(h.publisher, SignalPublisher)


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = SignalMonitorHarness()
    assert not h.is_running()
    h.start(duration_seconds=0.1)  # Run for a short duration
    # Give it a moment to start
    time.sleep(0.05)
    assert h.is_running()
    # Wait for it to finish
    time.sleep(0.2)
    assert not h.is_running()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])