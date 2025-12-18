"""
Data models for schema analysis and validation.

This module defines all the data structures used in schema analysis,
including table schemas, column information, and analysis results.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class DataType(str, Enum):
    """Supported data types for schema analysis."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    JSON = "json"
    ARRAY = "array"
    UNKNOWN = "unknown"


class ConflictType(str, Enum):
    """Types of schema conflicts."""
    DATA_TYPE_MISMATCH = "data_type_mismatch"
    NAMING_CONFLICT = "naming_conflict"
    MISSING_COLUMN = "missing_column"
    DUPLICATE_COLUMN = "duplicate_column"
    VALUE_RANGE_CONFLICT = "value_range_conflict"


class ColumnInfo(BaseModel):
    """Information about a single column in a table."""
    name: str = Field(..., description="Column name")
    data_type: DataType = Field(..., description="Detected data type")
    nullable: bool = Field(default=True, description="Whether column allows null values")
    unique_values: int = Field(..., ge=0, description="Number of unique values")
    sample_values: List[Any] = Field(default_factory=list, description="Sample values from the column")
    min_value: Optional[Union[int, float, str]] = Field(None, description="Minimum value (for numeric/date columns)")
    max_value: Optional[Union[int, float, str]] = Field(None, description="Maximum value (for numeric/date columns)")
    avg_length: Optional[float] = Field(None, description="Average length for string columns")
    null_count: int = Field(default=0, ge=0, description="Number of null values")
    total_count: int = Field(..., gt=0, description="Total number of values")


class TableSchema(BaseModel):
    """Schema information for a single table."""
    name: str = Field(..., description="Table name")
    source_id: str = Field(..., description="Source identifier")
    columns: List[ColumnInfo] = Field(..., description="Column information")
    row_count: int = Field(..., ge=0, description="Total number of rows")
    sample_data: Dict[str, List[Any]] = Field(default_factory=dict, description="Sample data by column")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ScoredColumn(BaseModel):
    """Column with relevance score for extraction."""
    table_name: str = Field(..., description="Source table name")
    column_info: ColumnInfo = Field(..., description="Column information")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance score for extraction")
    intent_alignment: float = Field(..., ge=0.0, le=1.0, description="Alignment with extraction intent")
    sector_relevance: float = Field(..., ge=0.0, le=1.0, description="Relevance to target sector")
    output_mapping: Optional[str] = Field(None, description="Mapped output field name")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in scoring")
    reasoning: str = Field(..., description="Explanation for the score")


class SchemaConflict(BaseModel):
    """Represents a conflict between schemas."""
    conflict_type: ConflictType = Field(..., description="Type of conflict")
    affected_columns: List[str] = Field(..., description="Columns involved in conflict")
    tables_involved: List[str] = Field(..., description="Tables involved in conflict")
    description: str = Field(..., description="Human-readable description of conflict")
    severity: float = Field(..., ge=0.0, le=1.0, description="Severity of conflict (0=minor, 1=critical)")
    suggested_resolution: Optional[str] = Field(None, description="Suggested resolution strategy")


class ConflictResolution(BaseModel):
    """Resolution strategy for schema conflicts."""
    conflict: SchemaConflict = Field(..., description="The conflict being resolved")
    resolution_strategy: str = Field(..., description="Strategy used for resolution")
    resolved_column: Optional[ColumnInfo] = Field(None, description="Resolved column definition")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in resolution")
    fallback_options: List[str] = Field(default_factory=list, description="Alternative resolution options")


class TableAnalysis(BaseModel):
    """Analysis results for a single table."""
    table_schema: TableSchema = Field(..., description="Original table schema")
    relevant_columns: List[ScoredColumn] = Field(..., description="Columns scored for relevance")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Overall table quality score")
    completeness: float = Field(..., ge=0.0, le=1.0, description="Data completeness score")
    consistency: float = Field(..., ge=0.0, le=1.0, description="Data consistency score")
    extraction_potential: float = Field(..., ge=0.0, le=1.0, description="Potential for successful extraction")
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)


class UnifiedSchema(BaseModel):
    """Unified schema after conflict resolution."""
    output_fields: Dict[str, ColumnInfo] = Field(..., description="Unified output field definitions")
    source_mappings: Dict[str, List[str]] = Field(..., description="Mapping from output fields to source columns")
    resolved_conflicts: List[ConflictResolution] = Field(..., description="Conflicts that were resolved")
    unresolved_conflicts: List[SchemaConflict] = Field(..., description="Conflicts that couldn't be resolved")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence in unified schema")
    quality_metrics: Dict[str, float] = Field(default_factory=dict, description="Quality metrics")


class ExtractionStrategy(BaseModel):
    """Strategy for extracting data based on schema analysis."""
    priority_fields: List[str] = Field(..., description="Fields to extract first (highest priority)")
    optional_fields: List[str] = Field(default_factory=list, description="Optional fields to extract if possible")
    join_requirements: Dict[str, List[str]] = Field(default_factory=dict, description="Required joins between tables")
    filtering_conditions: Dict[str, Any] = Field(default_factory=dict, description="Conditions for data filtering")
    aggregation_rules: Dict[str, str] = Field(default_factory=dict, description="Aggregation rules for fields")
    transformation_rules: Dict[str, str] = Field(default_factory=dict, description="Data transformation rules")
    estimated_complexity: float = Field(..., ge=0.0, le=1.0, description="Estimated extraction complexity")
    estimated_time: float = Field(..., ge=0.0, description="Estimated extraction time in seconds")


class SchemaAnalysis(BaseModel):
    """Complete schema analysis results."""
    request_id: str = Field(..., description="Request identifier")
    tables: List[TableAnalysis] = Field(..., description="Analysis for each table")
    scored_columns: List[ScoredColumn] = Field(..., description="All columns with relevance scores")
    unified_schema: UnifiedSchema = Field(..., description="Unified schema after conflict resolution")
    extraction_strategy: ExtractionStrategy = Field(..., description="Recommended extraction strategy")
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence in analysis")
    analysis_metadata: Dict[str, Any] = Field(default_factory=dict, description="Analysis metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow)