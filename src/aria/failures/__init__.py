"""Failure Taxonomy System for ARIA."""

from __future__ import annotations

from aria.failures.analyzer import FailureAnalyzer, FailureAnalysisReport, get_analyzer
from aria.failures.classifier import FailureClassifier, classify_failure
from aria.failures.clusterer import FailureClusterer, get_clusterer
from aria.failures.patterns import DetectedPattern, PatternDetector, PatternType
from aria.failures.store import FailureStore, get_failure_store

__all__ = [
    "DetectedPattern",
    "FailureAnalyzer",
    "FailureAnalysisReport",
    "FailureClassifier",
    "FailureClusterer",
    "FailureStore",
    "PatternDetector",
    "PatternType",
    "classify_failure",
    "get_analyzer",
    "get_clusterer",
    "get_failure_store",
]
