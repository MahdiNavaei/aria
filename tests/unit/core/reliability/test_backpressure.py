from __future__ import annotations

import pytest

from aria.core.reliability.backpressure import BucketConfig, InflightBackpressure, InflightConfig, TokenBucketLimiter


@pytest.mark.asyncio
async def test_token_bucket_blocks_and_returns_retry_after() -> None:
    limiter = TokenBucketLimiter(BucketConfig(rate_per_second=1.0, burst=1.0))
    first = await limiter.consume("network_api")
    second = await limiter.consume("network_api")
    assert first.allowed is True
    assert second.allowed is False
    assert second.retry_after_seconds > 0


def test_inflight_backpressure_pause_resume_thresholds() -> None:
    controller = InflightBackpressure(InflightConfig(max_inflight=8, pause_threshold=8, resume_threshold=4))
    assert controller.should_pause(8) is True
    assert controller.should_resume(4) is True
    assert controller.should_resume(7) is False

