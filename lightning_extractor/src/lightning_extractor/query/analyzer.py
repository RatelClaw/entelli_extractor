"""
Join analysis and optimization for multi-table queries.

This module provides intelligent analysis of table relationships
and optimal join strategies for complex queries.
"""

import logging
from typing import Dict, List, Optional, Set, Tuple

from ..schema.models import SchemaAnalysis, ScoredColumn, TableAnalysis, ColumnInfo
from .models import JoinStrategy, JoinCondition, JoinType

logger = logging.getLogger(__name__)


class JoinAnalyzer:
    """
    Analyzes table relationships and determines optimal join strategies.
    
    This class provides intelligent join analysis that:
    - Identifies potential join relationships between tables
    - Determines optimal join types and conditions
    - Calculates join complexity and estimated result sizes
    - Optimizes join order for performance
    """
    
    def __init__(self):
        """Initialize the join analyzer."""
        self.logger = logging.getLogger(__name__)
        
        # Common join patterns for different domains
        self.join_patterns = {
            'id_patterns': ['id', '_id', 'key', '_key'],
            'foreign_key_patterns': ['user_id', 'customer_id', 'account_id', 'profile_id'],
            'name_patterns': ['name', 'title', 'label'],
            'reference_patterns': ['ref', 'reference', 'code']
        }
    
    async def analyze_joins(
        self,
        relevant_columns: List[ScoredColumn],
        schema_analysis: SchemaAnalysis
    ) -> JoinStrategy:
        """
        Analyze and determine optimal join strategy for given columns.
        
        Args:
            relevant_columns: Columns that need to be joined
            schema_analysis: Complete schema analysis results
            
        Returns:
            Optimal join strategy
        """
        self.logger.info("Analyzing join requirements for multi-table query")
        
        try:
            # Get unique tables involved
            tables = list(set(col.table_name for col in relevant_columns))
            
            if len(tables) <= 1:
                # No joins needed
                return JoinStrategy(
                    tables=tables,
                    join_conditions=[],
                    join_order=tables,
                    estimated_rows=self._estimate_single_table_rows(tables[0], schema_analysis),
                    complexity_score=0.0
                )
            
            # Find potential join relationships
            join_relationships = await self._discover_join_relationships(
                tables, schema_analysis
            )
            
            # Determine optimal join conditions
            join_conditions = await self._determine_join_conditions(
                join_relationships, schema_analysis
            )
            
            # Optimize join order
            optimal_order = await self._optimize_join_order(
                tables, join_conditions, schema_analysis
            )
            
            # Calculate complexity and estimated rows
            complexity_score = self._calculate_join_complexity(join_conditions, tables)
            estimated_rows = self._estimate_join_result_size(
                join_conditions, schema_analysis
            )
            
            return JoinStrategy(
                tables=tables,
                join_conditions=join_conditions,
                join_order=optimal_order,
                estimated_rows=estimated_rows,
                complexity_score=complexity_score
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing joins: {e}")
            # Return simple strategy as fallback
            return JoinStrategy(
                tables=tables,
                join_conditions=[],
                join_order=tables,
                estimated_rows=1000,
                complexity_score=1.0
            )
    
    async def _discover_join_relationships(
        self,
        tables: List[str],
        schema_analysis: SchemaAnalysis
    ) -> Dict[Tuple[str, str], List[Tuple[str, str]]]:
        """
        Discover potential join relationships between tables.
        
        Args:
            tables: List of table names
            schema_analysis: Schema analysis results
            
        Returns:
            Dictionary mapping table pairs to potential join column pairs
        """
        relationships = {}
        
        # Create table analysis lookup
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        # Check all table pairs
        for i, table1 in enumerate(tables):
            for table2 in tables[i+1:]:
                join_candidates = []
                
                if table1 in table_analyses and table2 in table_analyses:
                    table1_analysis = table_analyses[table1]
                    table2_analysis = table_analyses[table2]
                    
                    # Find potential join columns
                    join_candidates = self._find_join_candidates(
                        table1_analysis, table2_analysis
                    )
                
                if join_candidates:
                    relationships[(table1, table2)] = join_candidates
        
        return relationships
    
    def _find_join_candidates(
        self,
        table1_analysis: TableAnalysis,
        table2_analysis: TableAnalysis
    ) -> List[Tuple[str, str]]:
        """
        Find potential join column pairs between two tables.
        
        Args:
            table1_analysis: Analysis of first table
            table2_analysis: Analysis of second table
            
        Returns:
            List of (table1_column, table2_column) pairs
        """
        candidates = []
        
        table1_columns = {col.name: col for col in table1_analysis.table_schema.columns}
        table2_columns = {col.name: col for col in table2_analysis.table_schema.columns}
        
        # Check for exact name matches
        for col1_name, col1_info in table1_columns.items():
            for col2_name, col2_info in table2_columns.items():
                if self._are_joinable_columns(col1_name, col1_info, col2_name, col2_info):
                    candidates.append((col1_name, col2_name))
        
        # Check for foreign key patterns
        candidates.extend(self._find_foreign_key_relationships(table1_columns, table2_columns))
        
        return candidates
    
    def _are_joinable_columns(
        self,
        col1_name: str,
        col1_info: ColumnInfo,
        col2_name: str,
        col2_info: ColumnInfo
    ) -> bool:
        """
        Check if two columns can be joined.
        
        Args:
            col1_name: First column name
            col1_info: First column info
            col2_name: Second column name
            col2_info: Second column info
            
        Returns:
            True if columns can be joined
        """
        # Must have compatible data types
        if not self._are_compatible_types(col1_info.data_type, col2_info.data_type):
            return False
        
        # Check for exact name match
        if col1_name.lower() == col2_name.lower():
            return True
        
        # Check for ID patterns
        if self._matches_id_pattern(col1_name) and self._matches_id_pattern(col2_name):
            return True
        
        # Check for foreign key patterns
        if self._is_foreign_key_relationship(col1_name, col2_name):
            return True
        
        return False
    
    def _are_compatible_types(self, type1: str, type2: str) -> bool:
        """
        Check if two data types are compatible for joins.
        
        Args:
            type1: First data type
            type2: Second data type
            
        Returns:
            True if types are compatible
        """
        # Exact match
        if type1 == type2:
            return True
        
        # Numeric compatibility
        numeric_types = {'integer', 'float'}
        if type1 in numeric_types and type2 in numeric_types:
            return True
        
        # String compatibility
        string_types = {'string', 'varchar', 'text'}
        if type1 in string_types and type2 in string_types:
            return True
        
        return False
    
    def _matches_id_pattern(self, column_name: str) -> bool:
        """
        Check if column name matches ID patterns.
        
        Args:
            column_name: Column name to check
            
        Returns:
            True if matches ID pattern
        """
        name_lower = column_name.lower()
        
        for pattern in self.join_patterns['id_patterns']:
            if pattern in name_lower:
                return True
        
        return False
    
    def _is_foreign_key_relationship(self, col1_name: str, col2_name: str) -> bool:
        """
        Check if columns represent a foreign key relationship.
        
        Args:
            col1_name: First column name
            col2_name: Second column name
            
        Returns:
            True if foreign key relationship exists
        """
        name1_lower = col1_name.lower()
        name2_lower = col2_name.lower()
        
        # Check if one is a foreign key to the other
        for pattern in self.join_patterns['foreign_key_patterns']:
            if pattern in name1_lower and 'id' in name2_lower:
                return True
            if pattern in name2_lower and 'id' in name1_lower:
                return True
        
        # Check for table_name + _id pattern
        if name1_lower.endswith('_id') and name2_lower == 'id':
            return True
        if name2_lower.endswith('_id') and name1_lower == 'id':
            return True
        
        return False
    
    def _find_foreign_key_relationships(
        self,
        table1_columns: Dict[str, ColumnInfo],
        table2_columns: Dict[str, ColumnInfo]
    ) -> List[Tuple[str, str]]:
        """
        Find foreign key relationships between tables.
        
        Args:
            table1_columns: Columns from first table
            table2_columns: Columns from second table
            
        Returns:
            List of foreign key relationships
        """
        relationships = []
        
        # Look for foreign key patterns
        for col1_name, col1_info in table1_columns.items():
            for col2_name, col2_info in table2_columns.items():
                if self._is_foreign_key_relationship(col1_name, col2_name):
                    if self._are_compatible_types(col1_info.data_type, col2_info.data_type):
                        relationships.append((col1_name, col2_name))
        
        return relationships
    
    async def _determine_join_conditions(
        self,
        join_relationships: Dict[Tuple[str, str], List[Tuple[str, str]]],
        schema_analysis: SchemaAnalysis
    ) -> List[JoinCondition]:
        """
        Determine optimal join conditions from relationships.
        
        Args:
            join_relationships: Discovered join relationships
            schema_analysis: Schema analysis results
            
        Returns:
            List of join conditions
        """
        join_conditions = []
        
        for (table1, table2), column_pairs in join_relationships.items():
            if not column_pairs:
                continue
            
            # Select best column pair for join
            best_pair = self._select_best_join_pair(
                column_pairs, table1, table2, schema_analysis
            )
            
            if best_pair:
                col1, col2 = best_pair
                join_type = self._determine_join_type(
                    table1, col1, table2, col2, schema_analysis
                )
                
                join_conditions.append(
                    JoinCondition(
                        left_table=table1,
                        left_column=col1,
                        right_table=table2,
                        right_column=col2,
                        join_type=join_type,
                        condition_operator="="
                    )
                )
        
        return join_conditions
    
    def _select_best_join_pair(
        self,
        column_pairs: List[Tuple[str, str]],
        table1: str,
        table2: str,
        schema_analysis: SchemaAnalysis
    ) -> Optional[Tuple[str, str]]:
        """
        Select the best column pair for joining.
        
        Args:
            column_pairs: Available column pairs
            table1: First table name
            table2: Second table name
            schema_analysis: Schema analysis results
            
        Returns:
            Best column pair or None
        """
        if not column_pairs:
            return None
        
        # Score each pair
        scored_pairs = []
        for col1, col2 in column_pairs:
            score = self._score_join_pair(col1, col2, table1, table2, schema_analysis)
            scored_pairs.append((score, (col1, col2)))
        
        # Return highest scoring pair
        scored_pairs.sort(reverse=True)
        return scored_pairs[0][1]
    
    def _score_join_pair(
        self,
        col1: str,
        col2: str,
        table1: str,
        table2: str,
        schema_analysis: SchemaAnalysis
    ) -> float:
        """
        Score a potential join pair.
        
        Args:
            col1: First column name
            col2: Second column name
            table1: First table name
            table2: Second table name
            schema_analysis: Schema analysis results
            
        Returns:
            Score for the join pair (higher is better)
        """
        score = 0.0
        
        # Prefer exact name matches
        if col1.lower() == col2.lower():
            score += 1.0
        
        # Prefer ID columns
        if self._matches_id_pattern(col1) and self._matches_id_pattern(col2):
            score += 0.8
        
        # Prefer foreign key relationships
        if self._is_foreign_key_relationship(col1, col2):
            score += 0.6
        
        # Consider uniqueness (higher uniqueness = better join candidate)
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        if table1 in table_analyses:
            table1_analysis = table_analyses[table1]
            for col_info in table1_analysis.table_schema.columns:
                if col_info.name == col1:
                    uniqueness_ratio = col_info.unique_values / max(col_info.total_count, 1)
                    score += uniqueness_ratio * 0.3
                    break
        
        return score
    
    def _determine_join_type(
        self,
        table1: str,
        col1: str,
        table2: str,
        col2: str,
        schema_analysis: SchemaAnalysis
    ) -> JoinType:
        """
        Determine the appropriate join type.
        
        Args:
            table1: First table name
            col1: First column name
            table2: Second table name
            col2: Second column name
            schema_analysis: Schema analysis results
            
        Returns:
            Appropriate join type
        """
        # Default to INNER JOIN for most cases
        # Can be enhanced with more sophisticated logic
        
        # Check if either column has high null count
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        col1_nullable = True
        col2_nullable = True
        
        if table1 in table_analyses:
            for col_info in table_analyses[table1].table_schema.columns:
                if col_info.name == col1:
                    null_ratio = col_info.null_count / max(col_info.total_count, 1)
                    col1_nullable = null_ratio > 0.1
                    break
        
        if table2 in table_analyses:
            for col_info in table_analyses[table2].table_schema.columns:
                if col_info.name == col2:
                    null_ratio = col_info.null_count / max(col_info.total_count, 1)
                    col2_nullable = null_ratio > 0.1
                    break
        
        # Use LEFT JOIN if right table has many nulls
        if col2_nullable and not col1_nullable:
            return JoinType.LEFT
        
        # Use INNER JOIN by default
        return JoinType.INNER
    
    async def _optimize_join_order(
        self,
        tables: List[str],
        join_conditions: List[JoinCondition],
        schema_analysis: SchemaAnalysis
    ) -> List[str]:
        """
        Optimize the order of joins for performance.
        
        Args:
            tables: List of table names
            join_conditions: Join conditions
            schema_analysis: Schema analysis results
            
        Returns:
            Optimized table order
        """
        if len(tables) <= 2:
            return tables
        
        # Get table sizes
        table_sizes = {}
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        for table in tables:
            if table in table_analyses:
                table_sizes[table] = table_analyses[table].table_schema.row_count
            else:
                table_sizes[table] = 1000  # Default estimate
        
        # Start with smallest table
        ordered_tables = [min(tables, key=lambda t: table_sizes.get(t, 1000))]
        remaining_tables = set(tables) - {ordered_tables[0]}
        
        # Add tables in order of join relationships and size
        while remaining_tables:
            next_table = self._find_next_table_to_join(
                ordered_tables, remaining_tables, join_conditions, table_sizes
            )
            
            if next_table:
                ordered_tables.append(next_table)
                remaining_tables.remove(next_table)
            else:
                # No direct join found, add smallest remaining table
                next_table = min(remaining_tables, key=lambda t: table_sizes.get(t, 1000))
                ordered_tables.append(next_table)
                remaining_tables.remove(next_table)
        
        return ordered_tables
    
    def _find_next_table_to_join(
        self,
        ordered_tables: List[str],
        remaining_tables: Set[str],
        join_conditions: List[JoinCondition],
        table_sizes: Dict[str, int]
    ) -> Optional[str]:
        """
        Find the next best table to join.
        
        Args:
            ordered_tables: Tables already in order
            remaining_tables: Tables not yet ordered
            join_conditions: Available join conditions
            table_sizes: Table size information
            
        Returns:
            Next table to join or None
        """
        candidates = []
        
        for table in remaining_tables:
            # Check if this table can join with any ordered table
            for ordered_table in ordered_tables:
                if self._has_join_condition(ordered_table, table, join_conditions):
                    size = table_sizes.get(table, 1000)
                    candidates.append((size, table))
                    break
        
        if candidates:
            # Return smallest candidate
            candidates.sort()
            return candidates[0][1]
        
        return None
    
    def _has_join_condition(
        self,
        table1: str,
        table2: str,
        join_conditions: List[JoinCondition]
    ) -> bool:
        """
        Check if there's a join condition between two tables.
        
        Args:
            table1: First table name
            table2: Second table name
            join_conditions: Available join conditions
            
        Returns:
            True if join condition exists
        """
        for condition in join_conditions:
            if ((condition.left_table == table1 and condition.right_table == table2) or
                (condition.left_table == table2 and condition.right_table == table1)):
                return True
        return False
    
    def _calculate_join_complexity(
        self,
        join_conditions: List[JoinCondition],
        tables: List[str]
    ) -> float:
        """
        Calculate complexity score for join strategy.
        
        Args:
            join_conditions: Join conditions
            tables: Tables involved
            
        Returns:
            Complexity score (0.0 to 1.0)
        """
        if len(tables) <= 1:
            return 0.0
        
        complexity = 0.0
        
        # Base complexity from number of tables
        complexity += (len(tables) - 1) * 0.2
        
        # Add complexity for each join
        complexity += len(join_conditions) * 0.1
        
        # Add complexity for non-inner joins
        for condition in join_conditions:
            if condition.join_type != JoinType.INNER:
                complexity += 0.1
        
        # Cap at 1.0
        return min(complexity, 1.0)
    
    def _estimate_join_result_size(
        self,
        join_conditions: List[JoinCondition],
        schema_analysis: SchemaAnalysis
    ) -> int:
        """
        Estimate the result size of joins.
        
        Args:
            join_conditions: Join conditions
            schema_analysis: Schema analysis results
            
        Returns:
            Estimated number of result rows
        """
        if not join_conditions:
            return 1000  # Default estimate
        
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        # Start with first table size
        first_condition = join_conditions[0]
        left_table = first_condition.left_table
        
        if left_table in table_analyses:
            result_size = table_analyses[left_table].table_schema.row_count
        else:
            result_size = 1000
        
        # Apply join selectivity for each additional join
        for condition in join_conditions:
            # Simple selectivity estimate (can be enhanced)
            selectivity = 0.1  # Assume 10% selectivity for joins
            
            right_table = condition.right_table
            if right_table in table_analyses:
                right_size = table_analyses[right_table].table_schema.row_count
                # Estimate result as geometric mean with selectivity
                result_size = int((result_size * right_size * selectivity) ** 0.5)
            else:
                result_size = int(result_size * selectivity)
        
        return max(result_size, 1)
    
    def _estimate_single_table_rows(
        self,
        table_name: str,
        schema_analysis: SchemaAnalysis
    ) -> int:
        """
        Estimate rows for single table query.
        
        Args:
            table_name: Table name
            schema_analysis: Schema analysis results
            
        Returns:
            Estimated number of rows
        """
        table_analyses = {ta.table_schema.name: ta for ta in schema_analysis.tables}
        
        if table_name in table_analyses:
            return table_analyses[table_name].table_schema.row_count
        else:
            return 1000  # Default estimate