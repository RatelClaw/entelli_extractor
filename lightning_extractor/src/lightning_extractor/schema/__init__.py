"""
Schema analysis and validation components for intelligent structured data processing.

This module provides components for analyzing dynamic table schemas, scoring column
relevance, and resolving conflicts across multiple data sources.
"""

from .analyzer import IntelligentSchemaAnalyzer
from .scorer import ColumnScorer
from .resolver import ConflictResolver
from .models import (
    TableSchema,
    ColumnInfo,
    SchemaAnalysis,
    TableAnalysis,
    ScoredColumn,
    UnifiedSchema,
    ExtractionStrategy,
    ConflictResolution,
    SchemaConflict,
)

__all__ = [
    "IntelligentSchemaAnalyzer",
    "ColumnScorer", 
    "ConflictResolver",
    "TableSchema",
    "ColumnInfo",
    "SchemaAnalysis",
    "TableAnalysis",
    "ScoredColumn",
    "UnifiedSchema",
    "ExtractionStrategy",
    "ConflictResolution",
    "SchemaConflict",
]