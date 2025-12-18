"""
Conflict Resolver for schema inconsistencies and data type mismatches.

This module provides the ConflictResolver class that handles data type
mismatches, naming conflicts, and schema evolution across multiple sources.
"""

import asyncio
import logging
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from ..core.models import ExtractionContext
from ..llm.provider import LLMProvider
from .models import (
    ScoredColumn,
    UnifiedSchema,
    SchemaConflict,
    ConflictResolution,
    ConflictType,
    ColumnInfo,
    DataType,
)

logger = logging.getLogger(__name__)


class ConflictResolver:
    """
    Resolves schema conflicts and data type mismatches across sources.
    
    This class handles naming conflicts, data type mismatches, missing columns,
    and schema evolution differences to create a unified schema for extraction.
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the conflict resolver.
        
        Args:
            llm_provider: LLM provider for semantic conflict resolution
        """
        self.llm_provider = llm_provider
        
        # Data type compatibility matrix
        self.type_compatibility = {
            DataType.STRING: {DataType.STRING},
            DataType.INTEGER: {DataType.INTEGER, DataType.FLOAT},
            DataType.FLOAT: {DataType.FLOAT, DataType.INTEGER},
            DataType.BOOLEAN: {DataType.BOOLEAN, DataType.STRING},
            DataType.DATE: {DataType.DATE, DataType.DATETIME, DataType.STRING},
            DataType.DATETIME: {DataType.DATETIME, DataType.DATE, DataType.STRING},
            DataType.JSON: {DataType.JSON, DataType.STRING},
            DataType.ARRAY: {DataType.ARRAY, DataType.JSON, DataType.STRING},
            DataType.UNKNOWN: set(DataType),  # Unknown can be converted to anything
        }
        
        # Type conversion priority (higher number = preferred type)
        self.type_priority = {
            DataType.UNKNOWN: 0,
            DataType.STRING: 1,
            DataType.BOOLEAN: 2,
            DataType.INTEGER: 3,
            DataType.FLOAT: 4,
            DataType.DATE: 5,
            DataType.DATETIME: 6,
            DataType.ARRAY: 7,
            DataType.JSON: 8,
        }
    
    async def resolve_conflicts(
        self,
        scored_columns: List[ScoredColumn],
        context: ExtractionContext
    ) -> UnifiedSchema:
        """
        Resolve conflicts and create unified schema.
        
        Args:
            scored_columns: All scored columns from different tables
            context: Extraction context
            
        Returns:
            Unified schema with resolved conflicts
        """
        logger.info(f"Resolving conflicts for {len(scored_columns)} columns")
        
        # Group columns by potential output field mapping
        field_groups = self._group_columns_by_output_field(scored_columns, context)
        
        # Detect conflicts within each group
        conflicts = await self._detect_conflicts(field_groups)
        
        # Resolve conflicts
        resolved_conflicts = []
        unresolved_conflicts = []
        
        for conflict in conflicts:
            resolution = await self._resolve_single_conflict(conflict, context)
            if resolution:
                resolved_conflicts.append(resolution)
            else:
                unresolved_conflicts.append(conflict)
        
        # Create unified output fields
        output_fields = await self._create_unified_fields(
            field_groups, resolved_conflicts, context
        )
        
        # Create source mappings
        source_mappings = self._create_source_mappings(
            field_groups, resolved_conflicts
        )
        
        # Calculate overall confidence
        confidence = self._calculate_unified_confidence(
            scored_columns, resolved_conflicts, unresolved_conflicts
        )
        
        # Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(
            scored_columns, resolved_conflicts, unresolved_conflicts
        )
        
        return UnifiedSchema(
            output_fields=output_fields,
            source_mappings=source_mappings,
            resolved_conflicts=resolved_conflicts,
            unresolved_conflicts=unresolved_conflicts,
            confidence=confidence,
            quality_metrics=quality_metrics
        )
    
    def _group_columns_by_output_field(
        self,
        scored_columns: List[ScoredColumn],
        context: ExtractionContext
    ) -> Dict[str, List[ScoredColumn]]:
        """Group columns by their potential output field mapping."""
        field_groups = defaultdict(list)
        unmapped_columns = []
        
        # Group columns with explicit output mappings
        for column in scored_columns:
            if column.output_mapping:
                field_groups[column.output_mapping].append(column)
            else:
                unmapped_columns.append(column)
        
        # Try to map unmapped columns to output schema fields
        for column in unmapped_columns:
            best_field = self._find_best_output_field_match(column, context)
            if best_field:
                field_groups[best_field].append(column)
            else:
                # Create a new field based on column name
                field_name = self._generate_field_name(column)
                field_groups[field_name].append(column)
        
        return dict(field_groups)
    
    def _find_best_output_field_match(
        self,
        column: ScoredColumn,
        context: ExtractionContext
    ) -> Optional[str]:
        """Find the best matching output field for an unmapped column."""
        if not context.output_schema:
            return None
        
        best_match = None
        best_score = 0.0
        
        for field_name in context.output_schema.keys():
            # Simple name similarity
            similarity = self._calculate_name_similarity(
                column.column_info.name, field_name
            )
            
            if similarity > best_score and similarity > 0.5:  # Threshold
                best_score = similarity
                best_match = field_name
        
        return best_match
    
    def _generate_field_name(self, column: ScoredColumn) -> str:
        """Generate a field name for unmapped columns."""
        # Use table name + column name to avoid conflicts
        return f"{column.table_name}_{column.column_info.name}"
    
    async def _detect_conflicts(
        self,
        field_groups: Dict[str, List[ScoredColumn]]
    ) -> List[SchemaConflict]:
        """Detect conflicts within field groups."""
        conflicts = []
        
        for field_name, columns in field_groups.items():
            if len(columns) <= 1:
                continue  # No conflicts possible with single column
            
            # Check for data type conflicts
            type_conflicts = self._detect_type_conflicts(field_name, columns)
            conflicts.extend(type_conflicts)
            
            # Check for naming conflicts
            naming_conflicts = self._detect_naming_conflicts(field_name, columns)
            conflicts.extend(naming_conflicts)
            
            # Check for value range conflicts
            range_conflicts = self._detect_range_conflicts(field_name, columns)
            conflicts.extend(range_conflicts)
        
        return conflicts
    
    def _detect_type_conflicts(
        self,
        field_name: str,
        columns: List[ScoredColumn]
    ) -> List[SchemaConflict]:
        """Detect data type conflicts between columns."""
        conflicts = []
        
        # Group columns by data type
        type_groups = defaultdict(list)
        for column in columns:
            type_groups[column.column_info.data_type].append(column)
        
        if len(type_groups) > 1:
            # Check if types are compatible
            types = set(type_groups.keys())
            
            # Find if any type is compatible with all others
            compatible = False
            for data_type in types:
                compatible_types = self.type_compatibility.get(data_type, set())
                if types.issubset(compatible_types):
                    compatible = True
                    break
            
            if not compatible:
                conflicts.append(SchemaConflict(
                    conflict_type=ConflictType.DATA_TYPE_MISMATCH,
                    affected_columns=[col.column_info.name for col in columns],
                    tables_involved=[col.table_name for col in columns],
                    description=f"Data type mismatch for field '{field_name}': {list(types)}",
                    severity=0.8,  # High severity for type mismatches
                    suggested_resolution="Convert to most general compatible type"
                ))
        
        return conflicts
    
    def _detect_naming_conflicts(
        self,
        field_name: str,
        columns: List[ScoredColumn]
    ) -> List[SchemaConflict]:
        """Detect naming conflicts between columns."""
        conflicts = []
        
        # Check for columns with very different names mapping to same field
        column_names = [col.column_info.name for col in columns]
        
        if len(set(column_names)) > 1:
            # Calculate name similarity between all pairs
            max_dissimilarity = 0.0
            
            for i, name1 in enumerate(column_names):
                for name2 in column_names[i+1:]:
                    similarity = self._calculate_name_similarity(name1, name2)
                    dissimilarity = 1.0 - similarity
                    max_dissimilarity = max(max_dissimilarity, dissimilarity)
            
            if max_dissimilarity > 0.7:  # High dissimilarity threshold
                conflicts.append(SchemaConflict(
                    conflict_type=ConflictType.NAMING_CONFLICT,
                    affected_columns=column_names,
                    tables_involved=[col.table_name for col in columns],
                    description=f"Naming conflict for field '{field_name}': {column_names}",
                    severity=0.4,  # Medium severity for naming conflicts
                    suggested_resolution="Use semantic analysis to determine best mapping"
                ))
        
        return conflicts
    
    def _detect_range_conflicts(
        self,
        field_name: str,
        columns: List[ScoredColumn]
    ) -> List[SchemaConflict]:
        """Detect value range conflicts between columns."""
        conflicts = []
        
        # Only check numeric columns
        numeric_columns = [
            col for col in columns
            if col.column_info.data_type in [DataType.INTEGER, DataType.FLOAT]
        ]
        
        if len(numeric_columns) > 1:
            ranges = []
            for col in numeric_columns:
                if col.column_info.min_value is not None and col.column_info.max_value is not None:
                    ranges.append((
                        float(col.column_info.min_value),
                        float(col.column_info.max_value),
                        col
                    ))
            
            if len(ranges) > 1:
                # Check for non-overlapping ranges
                for i, (min1, max1, col1) in enumerate(ranges):
                    for min2, max2, col2 in ranges[i+1:]:
                        # Check if ranges don't overlap
                        if max1 < min2 or max2 < min1:
                            conflicts.append(SchemaConflict(
                                conflict_type=ConflictType.VALUE_RANGE_CONFLICT,
                                affected_columns=[col1.column_info.name, col2.column_info.name],
                                tables_involved=[col1.table_name, col2.table_name],
                                description=f"Value range conflict for field '{field_name}': "
                                          f"[{min1}, {max1}] vs [{min2}, {max2}]",
                                severity=0.6,  # Medium-high severity
                                suggested_resolution="Normalize value ranges or use separate fields"
                            ))
        
        return conflicts
    
    async def _resolve_single_conflict(
        self,
        conflict: SchemaConflict,
        context: ExtractionContext
    ) -> Optional[ConflictResolution]:
        """Resolve a single schema conflict."""
        try:
            if conflict.conflict_type == ConflictType.DATA_TYPE_MISMATCH:
                return await self._resolve_type_conflict(conflict, context)
            elif conflict.conflict_type == ConflictType.NAMING_CONFLICT:
                return await self._resolve_naming_conflict(conflict, context)
            elif conflict.conflict_type == ConflictType.VALUE_RANGE_CONFLICT:
                return await self._resolve_range_conflict(conflict, context)
            else:
                logger.warning(f"Unknown conflict type: {conflict.conflict_type}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to resolve conflict: {e}")
            return None
    
    async def _resolve_type_conflict(
        self,
        conflict: SchemaConflict,
        context: ExtractionContext
    ) -> Optional[ConflictResolution]:
        """Resolve data type conflicts."""
        # Extract types from conflict description
        # This is a simplified approach - in practice, you'd have more context
        
        # Strategy: Convert to the most general compatible type
        # For now, use STRING as the most general type
        resolved_column = ColumnInfo(
            name="resolved_field",
            data_type=DataType.STRING,
            nullable=True,
            unique_values=1,
            total_count=1
        )
        
        return ConflictResolution(
            conflict=conflict,
            resolution_strategy="convert_to_string",
            resolved_column=resolved_column,
            confidence=0.7,
            fallback_options=["keep_separate_fields", "use_json_format"]
        )
    
    async def _resolve_naming_conflict(
        self,
        conflict: SchemaConflict,
        context: ExtractionContext
    ) -> Optional[ConflictResolution]:
        """Resolve naming conflicts using semantic analysis."""
        try:
            # Use LLM to determine the best field name
            prompt = f"""
            Given these column names that are mapped to the same output field, 
            determine the most appropriate unified name:
            
            Column names: {conflict.affected_columns}
            Tables: {conflict.tables_involved}
            Extraction intent: {context.intent.value}
            Target sector: {context.sector.value}
            
            Respond with only the best unified field name (no explanation).
            """
            
            response = await self.llm_provider.generate(prompt)
            unified_name = response.strip()
            
            resolved_column = ColumnInfo(
                name=unified_name,
                data_type=DataType.STRING,  # Default type
                nullable=True,
                unique_values=1,
                total_count=1
            )
            
            return ConflictResolution(
                conflict=conflict,
                resolution_strategy="semantic_name_unification",
                resolved_column=resolved_column,
                confidence=0.8,
                fallback_options=["use_first_column_name", "concatenate_names"]
            )
            
        except Exception as e:
            logger.error(f"LLM naming conflict resolution failed: {e}")
            
            # Fallback: use the first column name
            resolved_column = ColumnInfo(
                name=conflict.affected_columns[0],
                data_type=DataType.STRING,
                nullable=True,
                unique_values=1,
                total_count=1
            )
            
            return ConflictResolution(
                conflict=conflict,
                resolution_strategy="use_first_name",
                resolved_column=resolved_column,
                confidence=0.5,
                fallback_options=["manual_resolution_required"]
            )
    
    async def _resolve_range_conflict(
        self,
        conflict: SchemaConflict,
        context: ExtractionContext
    ) -> Optional[ConflictResolution]:
        """Resolve value range conflicts."""
        # Strategy: Normalize ranges or keep as separate fields
        resolved_column = ColumnInfo(
            name="normalized_value",
            data_type=DataType.FLOAT,
            nullable=True,
            unique_values=1,
            total_count=1
        )
        
        return ConflictResolution(
            conflict=conflict,
            resolution_strategy="normalize_ranges",
            resolved_column=resolved_column,
            confidence=0.6,
            fallback_options=["keep_separate_fields", "use_ratio_transformation"]
        )
    
    async def _create_unified_fields(
        self,
        field_groups: Dict[str, List[ScoredColumn]],
        resolved_conflicts: List[ConflictResolution],
        context: ExtractionContext
    ) -> Dict[str, ColumnInfo]:
        """Create unified field definitions."""
        unified_fields = {}
        
        # Create mapping from conflict to resolution
        conflict_resolutions = {
            tuple(sorted(res.conflict.affected_columns)): res
            for res in resolved_conflicts
        }
        
        for field_name, columns in field_groups.items():
            if len(columns) == 1:
                # No conflicts, use the column as-is
                unified_fields[field_name] = columns[0].column_info
            else:
                # Check if there's a resolution for this group
                column_names = tuple(sorted(col.column_info.name for col in columns))
                
                if column_names in conflict_resolutions:
                    # Use resolved column
                    resolution = conflict_resolutions[column_names]
                    if resolution.resolved_column:
                        unified_fields[field_name] = resolution.resolved_column
                else:
                    # No conflicts detected, merge columns
                    unified_fields[field_name] = self._merge_compatible_columns(columns)
        
        return unified_fields
    
    def _merge_compatible_columns(self, columns: List[ScoredColumn]) -> ColumnInfo:
        """Merge compatible columns into a single field definition."""
        # Use the highest-scoring column as base
        best_column = max(columns, key=lambda x: x.relevance_score)
        
        # Merge properties from all columns
        all_sample_values = []
        total_unique_values = 0
        total_count = 0
        total_null_count = 0
        
        for col in columns:
            all_sample_values.extend(col.column_info.sample_values)
            total_unique_values += col.column_info.unique_values
            total_count += col.column_info.total_count
            total_null_count += col.column_info.null_count
        
        # Determine the most appropriate data type
        types = [col.column_info.data_type for col in columns]
        unified_type = self._determine_unified_type(types)
        
        return ColumnInfo(
            name=best_column.column_info.name,
            data_type=unified_type,
            nullable=any(col.column_info.nullable for col in columns),
            unique_values=total_unique_values,
            sample_values=all_sample_values[:10],  # Limit sample size
            total_count=total_count,
            null_count=total_null_count
        )
    
    def _determine_unified_type(self, types: List[DataType]) -> DataType:
        """Determine the most appropriate unified type."""
        if not types:
            return DataType.UNKNOWN
        
        if len(set(types)) == 1:
            return types[0]
        
        # Find the type with highest priority that's compatible with all
        sorted_types = sorted(set(types), key=lambda t: self.type_priority[t], reverse=True)
        
        for candidate_type in sorted_types:
            compatible_types = self.type_compatibility.get(candidate_type, set())
            if all(t in compatible_types for t in types):
                return candidate_type
        
        # Fallback to STRING if no compatible type found
        return DataType.STRING
    
    def _create_source_mappings(
        self,
        field_groups: Dict[str, List[ScoredColumn]],
        resolved_conflicts: List[ConflictResolution]
    ) -> Dict[str, List[str]]:
        """Create mappings from output fields to source columns."""
        source_mappings = {}
        
        for field_name, columns in field_groups.items():
            source_columns = [
                f"{col.table_name}.{col.column_info.name}"
                for col in columns
            ]
            source_mappings[field_name] = source_columns
        
        return source_mappings
    
    def _calculate_unified_confidence(
        self,
        scored_columns: List[ScoredColumn],
        resolved_conflicts: List[ConflictResolution],
        unresolved_conflicts: List[SchemaConflict]
    ) -> float:
        """Calculate overall confidence in the unified schema."""
        if not scored_columns:
            return 0.0
        
        # Base confidence from column scores
        avg_column_confidence = sum(col.confidence for col in scored_columns) / len(scored_columns)
        
        # Penalty for unresolved conflicts
        conflict_penalty = len(unresolved_conflicts) * 0.1
        
        # Bonus for successfully resolved conflicts
        resolution_bonus = sum(res.confidence for res in resolved_conflicts) / max(len(resolved_conflicts), 1) * 0.1
        
        return max(0.0, min(1.0, avg_column_confidence - conflict_penalty + resolution_bonus))
    
    def _calculate_quality_metrics(
        self,
        scored_columns: List[ScoredColumn],
        resolved_conflicts: List[ConflictResolution],
        unresolved_conflicts: List[SchemaConflict]
    ) -> Dict[str, float]:
        """Calculate quality metrics for the unified schema."""
        if not scored_columns:
            return {}
        
        return {
            "avg_relevance_score": sum(col.relevance_score for col in scored_columns) / len(scored_columns),
            "avg_confidence": sum(col.confidence for col in scored_columns) / len(scored_columns),
            "conflict_resolution_rate": len(resolved_conflicts) / max(len(resolved_conflicts) + len(unresolved_conflicts), 1),
            "high_quality_columns_ratio": sum(1 for col in scored_columns if col.relevance_score > 0.7) / len(scored_columns),
        }
    
    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """Calculate similarity between two names."""
        name1_lower = name1.lower()
        name2_lower = name2.lower()
        
        # Exact match
        if name1_lower == name2_lower:
            return 1.0
        
        # Substring match
        if name1_lower in name2_lower or name2_lower in name1_lower:
            return 0.8
        
        # Word overlap
        words1 = set(name1_lower.replace('_', ' ').split())
        words2 = set(name2_lower.replace('_', ' ').split())
        
        if words1 & words2:  # Any common words
            overlap_ratio = len(words1 & words2) / len(words1 | words2)
            return overlap_ratio * 0.6
        
        return 0.0