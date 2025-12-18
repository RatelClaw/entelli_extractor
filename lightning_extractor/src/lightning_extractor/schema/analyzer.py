"""
Intelligent Schema Analyzer for dynamic table analysis.

This module provides the main IntelligentSchemaAnalyzer class that handles
varying columns and data types, scores column relevance, and creates
extraction strategies based on user intent and sector context.
"""

import asyncio
import logging
from typing import Dict, List, Optional

# Removed unused import
from ..core.models import ExtractionContext
from ..llm.provider import LLMProvider
from .models import (
    SchemaAnalysis,
    TableSchema,
    TableAnalysis,
    ScoredColumn,
    UnifiedSchema,
    ExtractionStrategy,
    ColumnInfo,
    DataType,
)
from .scorer import ColumnScorer
from .resolver import ConflictResolver

logger = logging.getLogger(__name__)


class IntelligentSchemaAnalyzer:
    """
    Intelligent schema analyzer that handles dynamic table analysis.
    
    This class analyzes table schemas with varying columns and data types,
    scores column relevance based on user intent and sector, and resolves
    conflicts across multiple data sources.
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        column_scorer: Optional[ColumnScorer] = None,
        conflict_resolver: Optional[ConflictResolver] = None
    ):
        """
        Initialize the schema analyzer.
        
        Args:
            llm_provider: LLM provider for semantic analysis
            column_scorer: Component for scoring column relevance
            conflict_resolver: Component for resolving schema conflicts
        """
        self.llm_provider = llm_provider
        self.column_scorer = column_scorer or ColumnScorer(llm_provider)
        self.conflict_resolver = conflict_resolver or ConflictResolver(llm_provider)
        
    async def analyze_schemas(
        self,
        tables: List[TableSchema],
        context: ExtractionContext
    ) -> SchemaAnalysis:
        """
        Analyze schemas and propose optimal extraction strategy.
        
        This method handles varying columns and data types across tables,
        scores column relevance based on user intent and sector, and
        creates a unified schema with conflict resolution.
        
        Args:
            tables: List of table schemas to analyze
            context: Extraction context with intent, sector, and requirements
            
        Returns:
            Complete schema analysis with extraction strategy
        """
        logger.info(f"Starting schema analysis for {len(tables)} tables")
        
        try:
            # Analyze each table in parallel
            table_analysis_tasks = [
                self._analyze_single_table(table, context)
                for table in tables
            ]
            
            table_analyses = await asyncio.gather(*table_analysis_tasks)
            
            # Score all columns for relevance
            all_scored_columns = []
            for analysis in table_analyses:
                all_scored_columns.extend(analysis.relevant_columns)
            
            # Create unified schema by resolving conflicts
            unified_schema = await self.conflict_resolver.resolve_conflicts(
                all_scored_columns, context
            )
            
            # Create extraction strategy
            extraction_strategy = await self._create_extraction_strategy(
                unified_schema, table_analyses, context
            )
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(
                table_analyses, unified_schema
            )
            
            return SchemaAnalysis(
                request_id=context.request_id,
                tables=table_analyses,
                scored_columns=all_scored_columns,
                unified_schema=unified_schema,
                extraction_strategy=extraction_strategy,
                overall_confidence=overall_confidence,
                analysis_metadata={
                    "total_tables": len(tables),
                    "total_columns": sum(len(t.columns) for t in tables),
                    "intent": context.intent.value,
                    "sector": context.sector.value,
                }
            )
            
        except Exception as e:
            logger.error(f"Schema analysis failed: {e}")
            raise
    
    async def _analyze_single_table(
        self,
        table: TableSchema,
        context: ExtractionContext
    ) -> TableAnalysis:
        """
        Analyze a single table schema.
        
        Args:
            table: Table schema to analyze
            context: Extraction context
            
        Returns:
            Analysis results for the table
        """
        logger.debug(f"Analyzing table: {table.name}")
        
        # Score columns for relevance
        scored_columns = await self.column_scorer.score_columns(
            table.columns, context, table.name
        )
        
        # Calculate quality metrics
        quality_score = self._calculate_table_quality(table)
        completeness = self._calculate_completeness(table)
        consistency = self._calculate_consistency(table)
        extraction_potential = self._calculate_extraction_potential(
            scored_columns, context
        )
        
        return TableAnalysis(
            table_schema=table,
            relevant_columns=scored_columns,
            quality_score=quality_score,
            completeness=completeness,
            consistency=consistency,
            extraction_potential=extraction_potential
        )
    
    def _calculate_table_quality(self, table: TableSchema) -> float:
        """
        Calculate overall quality score for a table.
        
        Args:
            table: Table schema to evaluate
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        if not table.columns:
            return 0.0
        
        # Factors that contribute to quality
        factors = []
        
        # Data completeness (non-null ratio)
        total_values = sum(col.total_count for col in table.columns)
        null_values = sum(col.null_count for col in table.columns)
        completeness = 1.0 - (null_values / total_values) if total_values > 0 else 0.0
        factors.append(completeness)
        
        # Data type diversity (having different types is good)
        unique_types = len(set(col.data_type for col in table.columns))
        type_diversity = min(unique_types / len(table.columns), 1.0)
        factors.append(type_diversity)
        
        # Column uniqueness (having unique values indicates good data)
        avg_uniqueness = sum(
            min(col.unique_values / col.total_count, 1.0) if col.total_count > 0 else 0.0
            for col in table.columns
        ) / len(table.columns)
        factors.append(avg_uniqueness)
        
        # Row count adequacy (more rows generally better, up to a point)
        row_adequacy = min(table.row_count / 1000, 1.0)  # Normalize to 1000 rows
        factors.append(row_adequacy)
        
        return sum(factors) / len(factors)
    
    def _calculate_completeness(self, table: TableSchema) -> float:
        """Calculate data completeness score."""
        if not table.columns:
            return 0.0
        
        total_values = sum(col.total_count for col in table.columns)
        null_values = sum(col.null_count for col in table.columns)
        
        return 1.0 - (null_values / total_values) if total_values > 0 else 0.0
    
    def _calculate_consistency(self, table: TableSchema) -> float:
        """Calculate data consistency score."""
        if not table.columns:
            return 0.0
        
        consistency_scores = []
        
        for col in table.columns:
            # Check for data type consistency (no unknown types)
            type_consistency = 1.0 if col.data_type != DataType.UNKNOWN else 0.5
            consistency_scores.append(type_consistency)
            
            # Check for value range consistency (no extreme outliers)
            if col.data_type in [DataType.INTEGER, DataType.FLOAT]:
                # Simple heuristic: if we have min/max values, consistency is good
                range_consistency = 1.0 if col.min_value is not None and col.max_value is not None else 0.7
                consistency_scores.append(range_consistency)
        
        return sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0.0
    
    def _calculate_extraction_potential(
        self,
        scored_columns: List[ScoredColumn],
        context: ExtractionContext
    ) -> float:
        """Calculate potential for successful extraction."""
        if not scored_columns:
            return 0.0
        
        # Average relevance score of all columns
        avg_relevance = sum(col.relevance_score for col in scored_columns) / len(scored_columns)
        
        # Bonus for having high-scoring columns
        high_score_bonus = sum(1 for col in scored_columns if col.relevance_score > 0.8) / len(scored_columns)
        
        # Intent alignment bonus
        avg_intent_alignment = sum(col.intent_alignment for col in scored_columns) / len(scored_columns)
        
        return (avg_relevance + high_score_bonus + avg_intent_alignment) / 3.0
    
    async def _create_extraction_strategy(
        self,
        unified_schema: UnifiedSchema,
        table_analyses: List[TableAnalysis],
        context: ExtractionContext
    ) -> ExtractionStrategy:
        """
        Create extraction strategy based on analysis results.
        
        Args:
            unified_schema: Unified schema after conflict resolution
            table_analyses: Analysis results for all tables
            context: Extraction context
            
        Returns:
            Extraction strategy with priorities and rules
        """
        # Determine priority fields based on confidence and required schema
        priority_fields = []
        optional_fields = []
        
        for field_name, field_info in unified_schema.output_fields.items():
            if field_name in context.output_schema:
                priority_fields.append(field_name)
            else:
                optional_fields.append(field_name)
        
        # Sort by confidence/relevance
        priority_fields.sort(key=lambda f: unified_schema.confidence, reverse=True)
        
        # Determine join requirements
        join_requirements = self._analyze_join_requirements(
            unified_schema, table_analyses
        )
        
        # Estimate complexity and time
        complexity = self._estimate_complexity(unified_schema, table_analyses)
        estimated_time = self._estimate_extraction_time(complexity, table_analyses)
        
        return ExtractionStrategy(
            priority_fields=priority_fields,
            optional_fields=optional_fields,
            join_requirements=join_requirements,
            filtering_conditions=self._create_filtering_conditions(context),
            aggregation_rules=self._create_aggregation_rules(context),
            transformation_rules=self._create_transformation_rules(context),
            estimated_complexity=complexity,
            estimated_time=estimated_time
        )
    
    def _analyze_join_requirements(
        self,
        unified_schema: UnifiedSchema,
        table_analyses: List[TableAnalysis]
    ) -> Dict[str, List[str]]:
        """Analyze which tables need to be joined."""
        join_requirements = {}
        
        # Simple heuristic: if multiple tables contribute to the same output field,
        # they may need to be joined
        for field_name, source_columns in unified_schema.source_mappings.items():
            tables_for_field = list(set(
                col.split('.')[0] for col in source_columns if '.' in col
            ))
            
            if len(tables_for_field) > 1:
                join_requirements[field_name] = tables_for_field
        
        return join_requirements
    
    def _create_filtering_conditions(self, context: ExtractionContext) -> Dict[str, any]:
        """Create filtering conditions based on context."""
        conditions = {}
        
        # Add sector-specific filters
        if context.sector.value == "finance":
            conditions["exclude_test_data"] = True
            conditions["require_valid_amounts"] = True
        elif context.sector.value == "healthcare":
            conditions["exclude_pii"] = True
            conditions["require_valid_dates"] = True
        
        return conditions
    
    def _create_aggregation_rules(self, context: ExtractionContext) -> Dict[str, str]:
        """Create aggregation rules based on intent."""
        rules = {}
        
        if context.intent.value == "persona":
            rules["demographics"] = "first_non_null"
            rules["preferences"] = "collect_all"
        elif context.intent.value == "financial_analysis":
            rules["amounts"] = "sum"
            rules["transactions"] = "count"
        
        return rules
    
    def _create_transformation_rules(self, context: ExtractionContext) -> Dict[str, str]:
        """Create transformation rules based on context."""
        rules = {}
        
        # Common transformations
        rules["dates"] = "standardize_format"
        rules["names"] = "normalize_case"
        rules["amounts"] = "convert_to_decimal"
        
        return rules
    
    def _estimate_complexity(
        self,
        unified_schema: UnifiedSchema,
        table_analyses: List[TableAnalysis]
    ) -> float:
        """Estimate extraction complexity."""
        factors = []
        
        # Number of tables
        table_factor = min(len(table_analyses) / 10, 1.0)
        factors.append(table_factor)
        
        # Number of conflicts resolved
        conflict_factor = min(len(unified_schema.resolved_conflicts) / 5, 1.0)
        factors.append(conflict_factor)
        
        # Number of joins required
        join_factor = min(len(unified_schema.source_mappings) / 10, 1.0)
        factors.append(join_factor)
        
        return sum(factors) / len(factors)
    
    def _estimate_extraction_time(
        self,
        complexity: float,
        table_analyses: List[TableAnalysis]
    ) -> float:
        """Estimate extraction time in seconds."""
        base_time = 2.0  # Base time in seconds
        
        # Add time based on complexity
        complexity_time = complexity * 5.0
        
        # Add time based on data volume
        total_rows = sum(analysis.table_schema.row_count for analysis in table_analyses)
        volume_time = min(total_rows / 10000, 3.0)  # Max 3 seconds for volume
        
        return base_time + complexity_time + volume_time
    
    def _calculate_overall_confidence(
        self,
        table_analyses: List[TableAnalysis],
        unified_schema: UnifiedSchema
    ) -> float:
        """Calculate overall confidence in the analysis."""
        if not table_analyses:
            return 0.0
        
        # Average extraction potential across tables
        avg_potential = sum(
            analysis.extraction_potential for analysis in table_analyses
        ) / len(table_analyses)
        
        # Unified schema confidence
        schema_confidence = unified_schema.confidence
        
        # Penalty for unresolved conflicts
        conflict_penalty = len(unified_schema.unresolved_conflicts) * 0.1
        
        return max(0.0, min(1.0, (avg_potential + schema_confidence) / 2.0 - conflict_penalty))