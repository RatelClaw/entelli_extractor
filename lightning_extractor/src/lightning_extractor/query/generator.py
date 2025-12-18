"""
Dynamic SQL query generator for structured data extraction.

This module provides intelligent query generation based on schema analysis
and extraction requirements, with support for multi-table joins and optimization.
"""

import logging
import uuid
from typing import Any, Dict, List, Optional

from ..core.interfaces import QueryGenerator
from ..core.models import ExtractionContext
from ..schema.models import SchemaAnalysis, ScoredColumn, TableAnalysis
from .models import (
    OptimizedQuery, QueryPlan, SelectColumn, JoinStrategy, 
    FilterCondition, QueryComplexity, AggregationType, JoinCondition, JoinType
)
from .optimizer import QueryOptimizer
from .analyzer import JoinAnalyzer

logger = logging.getLogger(__name__)


class DynamicQueryGenerator(QueryGenerator):
    """
    Generates optimized SQL queries for data extraction based on schema analysis.
    
    This class implements intelligent query generation that:
    - Analyzes schema relationships and generates optimal joins
    - Creates field-specific queries based on extraction requirements
    - Optimizes query execution order and complexity
    - Supports domain-specific patterns and optimizations
    """
    
    def __init__(
        self,
        query_optimizer: QueryOptimizer,
        join_analyzer: JoinAnalyzer
    ):
        """
        Initialize the dynamic query generator.
        
        Args:
            query_optimizer: Query optimization engine
            join_analyzer: Join analysis and optimization component
        """
        self.query_optimizer = query_optimizer
        self.join_analyzer = join_analyzer
        self.logger = logging.getLogger(__name__)
    
    async def generate_queries(
        self,
        schema_analysis: SchemaAnalysis,
        context: ExtractionContext
    ) -> List[OptimizedQuery]:
        """
        Generate optimized queries for extraction based on schema analysis.
        
        Args:
            schema_analysis: Results of schema analysis
            context: Extraction context with requirements
            
        Returns:
            List of optimized queries for execution
        """
        self.logger.info(f"Generating queries for request {context.request_id}")
        
        try:
            # Generate base queries for each output field
            base_queries = []
            for field_name, field_spec in context.output_schema.items():
                query = await self._generate_field_query(
                    field_name, field_spec, schema_analysis, context
                )
                if query:
                    base_queries.append(query)
            
            # Add optional field queries if they have good scoring
            for field_name, field_spec in context.optional_schema.items():
                # Only generate queries for optional fields with high-scoring columns
                if self._has_high_scoring_columns(field_name, schema_analysis):
                    query = await self._generate_field_query(
                        field_name, field_spec, schema_analysis, context
                    )
                    if query:
                        base_queries.append(query)
            
            # Optimize query execution order and dependencies
            optimized_queries = await self.query_optimizer.optimize(
                base_queries, schema_analysis
            )
            
            self.logger.info(f"Generated {len(optimized_queries)} optimized queries")
            return optimized_queries
            
        except Exception as e:
            self.logger.error(f"Error generating queries: {e}")
            raise
    
    async def _generate_field_query(
        self,
        field_name: str,
        field_spec: Any,
        schema_analysis: SchemaAnalysis,
        context: ExtractionContext
    ) -> Optional[OptimizedQuery]:
        """
        Generate query for a specific output field.
        
        Args:
            field_name: Name of the output field
            field_spec: Field specification from schema
            schema_analysis: Schema analysis results
            context: Extraction context
            
        Returns:
            Optimized query for the field or None if not possible
        """
        try:
            # Find relevant columns for this field
            relevant_columns = self._find_relevant_columns(
                field_name, schema_analysis
            )
            
            if not relevant_columns:
                self.logger.warning(f"No relevant columns found for field {field_name}")
                return None
            
            # Determine if joins are needed
            tables_needed = list(set(col.table_name for col in relevant_columns))
            
            if len(tables_needed) == 1:
                # Single table query
                query_plan = await self._create_single_table_plan(
                    field_name, relevant_columns[0], field_spec, context
                )
            else:
                # Multi-table query with joins
                join_strategy = await self.join_analyzer.analyze_joins(
                    relevant_columns, schema_analysis
                )
                query_plan = await self._create_multi_table_plan(
                    field_name, relevant_columns, join_strategy, field_spec, context
                )
            
            # Generate SQL from plan
            sql = self._build_sql_from_plan(query_plan)
            
            # Calculate execution priority and complexity
            priority = self._calculate_priority(field_spec, query_plan)
            complexity = self._assess_complexity(query_plan)
            
            return OptimizedQuery(
                query_id=str(uuid.uuid4()),
                sql=sql,
                field_name=field_name,
                execution_priority=priority,
                estimated_rows=query_plan.join_strategy.estimated_rows if query_plan.join_strategy else 1000,
                estimated_time=self._estimate_execution_time(query_plan),
                complexity=complexity,
                dependencies=self._identify_dependencies(field_name, context),
                parameters=self._extract_parameters(query_plan),
                tables_used=query_plan.from_tables,
                indexes_recommended=self._recommend_indexes(query_plan),
                optimization_notes=self._generate_optimization_notes(query_plan)
            )
            
        except Exception as e:
            self.logger.error(f"Error generating query for field {field_name}: {e}")
            return None
    
    def _find_relevant_columns(
        self,
        field_name: str,
        schema_analysis: SchemaAnalysis
    ) -> List[ScoredColumn]:
        """
        Find columns relevant to a specific output field.
        
        Args:
            field_name: Target output field name
            schema_analysis: Schema analysis results
            
        Returns:
            List of relevant scored columns
        """
        relevant_columns = []
        
        for scored_column in schema_analysis.scored_columns:
            # Check if column is mapped to this field
            if scored_column.output_mapping == field_name:
                relevant_columns.append(scored_column)
                continue
            
            # Check semantic similarity with field name
            if self._is_semantically_similar(field_name, scored_column.column_info.name):
                relevant_columns.append(scored_column)
                continue
            
            # Check if column has high relevance score for this context
            if scored_column.relevance_score > 0.7:
                relevant_columns.append(scored_column)
        
        # Sort by relevance score (highest first)
        relevant_columns.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Return top candidates (limit to avoid overly complex queries)
        return relevant_columns[:3]
    
    def _is_semantically_similar(self, field_name: str, column_name: str) -> bool:
        """
        Check if field name and column name are semantically similar.
        
        Args:
            field_name: Output field name
            column_name: Database column name
            
        Returns:
            True if names are semantically similar
        """
        # Simple similarity check - can be enhanced with NLP
        field_lower = field_name.lower().replace('_', '').replace('-', '')
        column_lower = column_name.lower().replace('_', '').replace('-', '')
        
        # Exact match
        if field_lower == column_lower:
            return True
        
        # One contains the other
        if field_lower in column_lower or column_lower in field_lower:
            return True
        
        # Common patterns
        similarity_patterns = [
            (field_lower, column_lower),
            (field_lower + 'id', column_lower),
            (field_lower, column_lower + 'id'),
            (field_lower + 'name', column_lower),
            (field_lower, column_lower + 'name')
        ]
        
        for pattern1, pattern2 in similarity_patterns:
            if pattern1 == pattern2:
                return True
        
        return False
    
    async def _create_single_table_plan(
        self,
        field_name: str,
        scored_column: ScoredColumn,
        field_spec: Any,
        context: ExtractionContext
    ) -> QueryPlan:
        """
        Create query plan for single table extraction.
        
        Args:
            field_name: Output field name
            scored_column: Relevant column information
            field_spec: Field specification
            context: Extraction context
            
        Returns:
            Query plan for single table
        """
        select_columns = [
            SelectColumn(
                table_name=scored_column.table_name,
                column_name=scored_column.column_info.name,
                alias=field_name,
                aggregation=self._determine_aggregation(field_spec, scored_column),
                transformation=self._determine_transformation(field_spec, scored_column)
            )
        ]
        
        # Add filters based on context and field spec
        where_conditions = self._build_filter_conditions(
            scored_column.table_name, field_spec, context
        )
        
        return QueryPlan(
            query_id=str(uuid.uuid4()),
            target_field=field_name,
            select_columns=select_columns,
            from_tables=[scored_column.table_name],
            where_conditions=where_conditions
        )
    
    async def _create_multi_table_plan(
        self,
        field_name: str,
        relevant_columns: List[ScoredColumn],
        join_strategy: JoinStrategy,
        field_spec: Any,
        context: ExtractionContext
    ) -> QueryPlan:
        """
        Create query plan for multi-table extraction with joins.
        
        Args:
            field_name: Output field name
            relevant_columns: Relevant columns from multiple tables
            join_strategy: Join strategy for tables
            field_spec: Field specification
            context: Extraction context
            
        Returns:
            Query plan for multi-table extraction
        """
        # Create select columns from all relevant columns
        select_columns = []
        for i, scored_column in enumerate(relevant_columns):
            alias = f"{field_name}_{i}" if i > 0 else field_name
            
            select_columns.append(
                SelectColumn(
                    table_name=scored_column.table_name,
                    column_name=scored_column.column_info.name,
                    alias=alias,
                    aggregation=self._determine_aggregation(field_spec, scored_column),
                    transformation=self._determine_transformation(field_spec, scored_column)
                )
            )
        
        # Build filter conditions for all tables
        where_conditions = []
        for table in join_strategy.tables:
            table_conditions = self._build_filter_conditions(table, field_spec, context)
            where_conditions.extend(table_conditions)
        
        return QueryPlan(
            query_id=str(uuid.uuid4()),
            target_field=field_name,
            select_columns=select_columns,
            from_tables=join_strategy.tables,
            join_strategy=join_strategy,
            where_conditions=where_conditions
        )
    
    def _build_sql_from_plan(self, query_plan: QueryPlan) -> str:
        """
        Build SQL query from query plan.
        
        Args:
            query_plan: Query execution plan
            
        Returns:
            Generated SQL query string
        """
        # SELECT clause
        select_parts = []
        for col in query_plan.select_columns:
            col_expr = f"{col.table_name}.{col.column_name}"
            
            # Apply transformation if specified
            if col.transformation:
                col_expr = col.transformation.format(column=col_expr)
            
            # Apply aggregation if specified
            if col.aggregation:
                col_expr = f"{col.aggregation.value}({col_expr})"
            
            # Add alias if specified
            if col.alias:
                col_expr += f" AS {col.alias}"
            
            select_parts.append(col_expr)
        
        sql = f"SELECT {', '.join(select_parts)}"
        
        # FROM clause
        main_table = query_plan.from_tables[0]
        sql += f"\nFROM {main_table}"
        
        # JOIN clauses
        if query_plan.join_strategy:
            for join_condition in query_plan.join_strategy.join_conditions:
                sql += f"\n{join_condition.join_type.value} JOIN {join_condition.right_table}"
                sql += f" ON {join_condition.left_table}.{join_condition.left_column}"
                sql += f" {join_condition.condition_operator} {join_condition.right_table}.{join_condition.right_column}"
        
        # WHERE clause
        if query_plan.where_conditions:
            where_parts = []
            for condition in query_plan.where_conditions:
                condition_str = f"{condition.column} {condition.operator} "
                if isinstance(condition.value, str):
                    condition_str += f"'{condition.value}'"
                else:
                    condition_str += str(condition.value)
                where_parts.append(condition_str)
            
            sql += f"\nWHERE {f' {query_plan.where_conditions[0].logical_operator} '.join(where_parts)}"
        
        # GROUP BY clause
        if query_plan.group_by_columns:
            sql += f"\nGROUP BY {', '.join(query_plan.group_by_columns)}"
        
        # HAVING clause
        if query_plan.having_conditions:
            having_parts = []
            for condition in query_plan.having_conditions:
                condition_str = f"{condition.column} {condition.operator} "
                if isinstance(condition.value, str):
                    condition_str += f"'{condition.value}'"
                else:
                    condition_str += str(condition.value)
                having_parts.append(condition_str)
            
            sql += f"\nHAVING {f' {query_plan.having_conditions[0].logical_operator} '.join(having_parts)}"
        
        # ORDER BY clause
        if query_plan.order_by_columns:
            sql += f"\nORDER BY {', '.join(query_plan.order_by_columns)}"
        
        # LIMIT clause
        if query_plan.limit_count:
            sql += f"\nLIMIT {query_plan.limit_count}"
        
        return sql
    
    def _has_high_scoring_columns(
        self,
        field_name: str,
        schema_analysis: SchemaAnalysis
    ) -> bool:
        """
        Check if field has high-scoring columns available.
        
        Args:
            field_name: Field name to check
            schema_analysis: Schema analysis results
            
        Returns:
            True if high-scoring columns are available
        """
        for scored_column in schema_analysis.scored_columns:
            if (scored_column.output_mapping == field_name or 
                self._is_semantically_similar(field_name, scored_column.column_info.name)):
                if scored_column.relevance_score > 0.6:
                    return True
        return False
    
    def _determine_aggregation(
        self,
        field_spec: Any,
        scored_column: ScoredColumn
    ) -> Optional[AggregationType]:
        """
        Determine if aggregation is needed for the field.
        
        Args:
            field_spec: Field specification
            scored_column: Column information
            
        Returns:
            Aggregation type if needed
        """
        # Simple heuristics - can be enhanced based on field_spec
        if isinstance(field_spec, dict):
            if field_spec.get('aggregation'):
                agg_type = field_spec['aggregation'].upper()
                try:
                    return AggregationType(agg_type)
                except ValueError:
                    pass
        
        # Default aggregation based on data type and uniqueness
        if scored_column.column_info.unique_values < scored_column.column_info.total_count * 0.1:
            # Low uniqueness suggests aggregation might be useful
            if scored_column.column_info.data_type in ['integer', 'float']:
                return AggregationType.AVG
            else:
                return AggregationType.COUNT
        
        return None
    
    def _determine_transformation(
        self,
        field_spec: Any,
        scored_column: ScoredColumn
    ) -> Optional[str]:
        """
        Determine if transformation is needed for the field.
        
        Args:
            field_spec: Field specification
            scored_column: Column information
            
        Returns:
            Transformation expression if needed
        """
        if isinstance(field_spec, dict):
            if field_spec.get('transformation'):
                return field_spec['transformation']
        
        # Default transformations based on data type
        if scored_column.column_info.data_type == 'date':
            return "DATE({column})"
        elif scored_column.column_info.data_type == 'datetime':
            return "DATETIME({column})"
        
        return None
    
    def _build_filter_conditions(
        self,
        table_name: str,
        field_spec: Any,
        context: ExtractionContext
    ) -> List[FilterCondition]:
        """
        Build filter conditions for a table based on context.
        
        Args:
            table_name: Table name
            field_spec: Field specification
            context: Extraction context
            
        Returns:
            List of filter conditions
        """
        conditions = []
        
        # Add filters from field specification
        if isinstance(field_spec, dict) and 'filters' in field_spec:
            for filter_def in field_spec['filters']:
                conditions.append(
                    FilterCondition(
                        column=f"{table_name}.{filter_def['column']}",
                        operator=filter_def['operator'],
                        value=filter_def['value']
                    )
                )
        
        # Add sector-specific filters
        if context.sector == "finance":
            # Add common financial filters
            conditions.append(
                FilterCondition(
                    column=f"{table_name}.status",
                    operator="!=",
                    value="deleted"
                )
            )
        
        return conditions
    
    def _calculate_priority(self, field_spec: Any, query_plan: QueryPlan) -> int:
        """
        Calculate execution priority for the query.
        
        Args:
            field_spec: Field specification
            query_plan: Query plan
            
        Returns:
            Priority level (1=highest)
        """
        priority = 5  # Default priority
        
        # Higher priority for required fields
        if isinstance(field_spec, dict):
            if field_spec.get('required', True):
                priority -= 2
        
        # Lower priority for complex queries
        if len(query_plan.from_tables) > 2:
            priority += 1
        
        if query_plan.join_strategy and query_plan.join_strategy.complexity_score > 0.7:
            priority += 1
        
        return max(1, min(10, priority))
    
    def _assess_complexity(self, query_plan: QueryPlan) -> QueryComplexity:
        """
        Assess query complexity level.
        
        Args:
            query_plan: Query plan
            
        Returns:
            Complexity level
        """
        complexity_score = 0
        
        # Table count
        complexity_score += len(query_plan.from_tables) * 0.2
        
        # Join complexity
        if query_plan.join_strategy:
            complexity_score += query_plan.join_strategy.complexity_score * 0.3
        
        # Condition count
        complexity_score += len(query_plan.where_conditions) * 0.1
        
        # Aggregation complexity
        for col in query_plan.select_columns:
            if col.aggregation:
                complexity_score += 0.1
            if col.transformation:
                complexity_score += 0.1
        
        if complexity_score < 0.3:
            return QueryComplexity.SIMPLE
        elif complexity_score < 0.6:
            return QueryComplexity.MODERATE
        elif complexity_score < 0.8:
            return QueryComplexity.COMPLEX
        else:
            return QueryComplexity.VERY_COMPLEX
    
    def _estimate_execution_time(self, query_plan: QueryPlan) -> float:
        """
        Estimate query execution time in seconds.
        
        Args:
            query_plan: Query plan
            
        Returns:
            Estimated execution time
        """
        base_time = 0.1  # Base execution time
        
        # Add time for each table
        base_time += len(query_plan.from_tables) * 0.05
        
        # Add time for joins
        if query_plan.join_strategy:
            base_time += len(query_plan.join_strategy.join_conditions) * 0.1
            base_time += query_plan.join_strategy.estimated_rows / 10000  # Row processing time
        
        # Add time for conditions
        base_time += len(query_plan.where_conditions) * 0.02
        
        return base_time
    
    def _identify_dependencies(self, field_name: str, context: ExtractionContext) -> List[str]:
        """
        Identify dependencies on other queries.
        
        Args:
            field_name: Current field name
            context: Extraction context
            
        Returns:
            List of dependent field names
        """
        dependencies = []
        
        # Check if field depends on other fields in the schema
        if isinstance(context.output_schema.get(field_name), dict):
            field_spec = context.output_schema[field_name]
            if 'depends_on' in field_spec:
                dependencies.extend(field_spec['depends_on'])
        
        return dependencies
    
    def _extract_parameters(self, query_plan: QueryPlan) -> Dict[str, Any]:
        """
        Extract parameters from query plan.
        
        Args:
            query_plan: Query plan
            
        Returns:
            Dictionary of parameters
        """
        parameters = {}
        
        # Extract parameters from filter conditions
        for i, condition in enumerate(query_plan.where_conditions):
            if isinstance(condition.value, str) and condition.value.startswith('$'):
                parameters[f"param_{i}"] = condition.value[1:]  # Remove $ prefix
        
        return parameters
    
    def _recommend_indexes(self, query_plan: QueryPlan) -> List[str]:
        """
        Recommend indexes for query optimization.
        
        Args:
            query_plan: Query plan
            
        Returns:
            List of recommended indexes
        """
        indexes = []
        
        # Recommend indexes for join columns
        if query_plan.join_strategy:
            for join_condition in query_plan.join_strategy.join_conditions:
                indexes.append(f"{join_condition.left_table}({join_condition.left_column})")
                indexes.append(f"{join_condition.right_table}({join_condition.right_column})")
        
        # Recommend indexes for filter columns
        for condition in query_plan.where_conditions:
            column_parts = condition.column.split('.')
            if len(column_parts) == 2:
                table, column = column_parts
                indexes.append(f"{table}({column})")
        
        return list(set(indexes))  # Remove duplicates
    
    def _generate_optimization_notes(self, query_plan: QueryPlan) -> List[str]:
        """
        Generate optimization notes for the query.
        
        Args:
            query_plan: Query plan
            
        Returns:
            List of optimization notes
        """
        notes = []
        
        if len(query_plan.from_tables) > 3:
            notes.append("Consider breaking down into smaller queries for better performance")
        
        if query_plan.join_strategy and query_plan.join_strategy.complexity_score > 0.8:
            notes.append("High join complexity - ensure proper indexing")
        
        if len(query_plan.where_conditions) == 0:
            notes.append("No filters applied - consider adding filters to reduce result set")
        
        return notes