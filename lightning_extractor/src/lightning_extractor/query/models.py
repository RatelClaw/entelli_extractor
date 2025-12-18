"""
Data models for query generation and optimization.

This module defines all the data structures used in query generation,
including query plans, join strategies, and optimization results.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field


class JoinType(str, Enum):
    """Types of SQL joins."""
    INNER = "INNER"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    FULL = "FULL"
    CROSS = "CROSS"


class QueryComplexity(str, Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    VERY_COMPLEX = "very_complex"


class AggregationType(str, Enum):
    """Types of aggregation functions."""
    COUNT = "COUNT"
    SUM = "SUM"
    AVG = "AVG"
    MIN = "MIN"
    MAX = "MAX"
    GROUP_CONCAT = "GROUP_CONCAT"
    DISTINCT_COUNT = "COUNT(DISTINCT)"


class JoinCondition(BaseModel):
    """Represents a join condition between tables."""
    left_table: str = Field(..., description="Left table name")
    left_column: str = Field(..., description="Left table column")
    right_table: str = Field(..., description="Right table name")
    right_column: str = Field(..., description="Right table column")
    join_type: JoinType = Field(default=JoinType.INNER, description="Type of join")
    condition_operator: str = Field(default="=", description="Join condition operator")


class SelectColumn(BaseModel):
    """Represents a column in SELECT clause."""
    table_name: str = Field(..., description="Source table name")
    column_name: str = Field(..., description="Column name")
    alias: Optional[str] = Field(None, description="Column alias")
    aggregation: Optional[AggregationType] = Field(None, description="Aggregation function")
    transformation: Optional[str] = Field(None, description="SQL transformation expression")


class FilterCondition(BaseModel):
    """Represents a WHERE clause condition."""
    column: str = Field(..., description="Column name (with table prefix if needed)")
    operator: str = Field(..., description="Comparison operator")
    value: Any = Field(..., description="Filter value")
    logical_operator: str = Field(default="AND", description="Logical operator (AND/OR)")


class JoinStrategy(BaseModel):
    """Strategy for joining tables."""
    tables: List[str] = Field(..., description="Tables involved in joins")
    join_conditions: List[JoinCondition] = Field(..., description="Join conditions")
    join_order: List[str] = Field(..., description="Optimal order for joins")
    estimated_rows: int = Field(..., ge=0, description="Estimated result rows")
    complexity_score: float = Field(..., ge=0.0, le=1.0, description="Join complexity score")


class QueryPlan(BaseModel):
    """Execution plan for a query."""
    query_id: str = Field(..., description="Unique query identifier")
    target_field: str = Field(..., description="Target output field")
    select_columns: List[SelectColumn] = Field(..., description="Columns to select")
    from_tables: List[str] = Field(..., description="Source tables")
    join_strategy: Optional[JoinStrategy] = Field(None, description="Join strategy if multiple tables")
    where_conditions: List[FilterCondition] = Field(default_factory=list, description="Filter conditions")
    group_by_columns: List[str] = Field(default_factory=list, description="GROUP BY columns")
    having_conditions: List[FilterCondition] = Field(default_factory=list, description="HAVING conditions")
    order_by_columns: List[str] = Field(default_factory=list, description="ORDER BY columns")
    limit_count: Optional[int] = Field(None, description="LIMIT clause")


class OptimizedQuery(BaseModel):
    """Optimized SQL query with metadata."""
    query_id: str = Field(..., description="Unique query identifier")
    sql: str = Field(..., description="Generated SQL query")
    field_name: str = Field(..., description="Target output field name")
    execution_priority: int = Field(..., ge=1, description="Execution priority (1=highest)")
    estimated_rows: int = Field(..., ge=0, description="Estimated result rows")
    estimated_time: float = Field(..., ge=0.0, description="Estimated execution time in seconds")
    complexity: QueryComplexity = Field(..., description="Query complexity level")
    dependencies: List[str] = Field(default_factory=list, description="Dependencies on other queries")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Query parameters")
    tables_used: List[str] = Field(..., description="Tables used in query")
    indexes_recommended: List[str] = Field(default_factory=list, description="Recommended indexes")
    optimization_notes: List[str] = Field(default_factory=list, description="Optimization notes")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class QueryExecutionPlan(BaseModel):
    """Plan for executing multiple queries."""
    request_id: str = Field(..., description="Request identifier")
    queries: List[OptimizedQuery] = Field(..., description="Optimized queries")
    execution_order: List[str] = Field(..., description="Optimal execution order by query_id")
    parallel_groups: List[List[str]] = Field(..., description="Groups of queries that can run in parallel")
    total_estimated_time: float = Field(..., ge=0.0, description="Total estimated execution time")
    resource_requirements: Dict[str, Any] = Field(default_factory=dict, description="Resource requirements")
    optimization_strategy: str = Field(..., description="Overall optimization strategy used")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DomainPattern(BaseModel):
    """Domain-specific query pattern."""
    domain: str = Field(..., description="Domain name (financial, banking, etc.)")
    pattern_name: str = Field(..., description="Pattern identifier")
    table_patterns: List[str] = Field(..., description="Table name patterns")
    column_patterns: Dict[str, List[str]] = Field(..., description="Column patterns by category")
    join_patterns: List[JoinCondition] = Field(default_factory=list, description="Common join patterns")
    filter_patterns: List[FilterCondition] = Field(default_factory=list, description="Common filter patterns")
    aggregation_patterns: Dict[str, AggregationType] = Field(default_factory=dict, description="Aggregation patterns")
    optimization_hints: List[str] = Field(default_factory=list, description="Optimization hints")


class QueryOptimizationResult(BaseModel):
    """Result of query optimization process."""
    original_queries: List[OptimizedQuery] = Field(..., description="Original queries")
    optimized_queries: List[OptimizedQuery] = Field(..., description="Optimized queries")
    execution_plan: QueryExecutionPlan = Field(..., description="Execution plan")
    optimization_applied: List[str] = Field(..., description="Optimizations applied")
    performance_improvement: float = Field(..., description="Estimated performance improvement percentage")
    optimization_time: float = Field(..., ge=0.0, description="Time spent on optimization")