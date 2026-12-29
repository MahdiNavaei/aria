# Phase01 Upgrade Diff Summary

## Files Changed
- src/aria/adapters/kafka/event_bus.py
- src/aria/api/websocket/server.py
- src/aria/core/brain/graph.py
- src/aria/models/events/envelope.py
- tests/integration/test_websocket.py
- tests/unit/adapters/test_kafka_event_bus.py
- tests/unit/core/brain/test_graph_resilience.py

## Files Added
- scripts/qa_phase1_boot_determinism.py
- scripts/qa_phase1_generate_fingerprints.py
- tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py

## Diff Stat
```text
 src/aria/adapters/kafka/event_bus.py           | 248 ++++++++++++++++++++++++-
 src/aria/api/websocket/server.py               | 194 +++++++++++++++++--
 src/aria/core/brain/graph.py                   | 156 ++++++++++------
 src/aria/models/events/envelope.py             |  71 ++++++-
 tests/integration/test_websocket.py            |  28 +++
 tests/unit/adapters/test_kafka_event_bus.py    |  36 +++-
 tests/unit/core/brain/test_graph_resilience.py |  41 +++-
 7 files changed, 683 insertions(+), 91 deletions(-)
```
