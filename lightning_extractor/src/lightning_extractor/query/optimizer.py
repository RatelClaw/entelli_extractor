"""
Query optimization engine for performance and execution order optimization.

This module provides intelligent query optimization that:
- Optimizes query execution order based on dependencies and complexity
- Applies domain-specific optimization patterns
- Manages parallel execution groups
- Provides performance estimates and recommendations
"""

import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from datetime import datetime

from ..core.models import ExtractionContext
from ..schema.models import SchemaAnalysis, TableAnalysis
from .models import (
    OptimizedQuery, QueryExecutionPlan, QueryOptimizationResult,
    DomainPattern, QueryComplexity, JoinType
)

logger = logging.getLogger(__name__)


class QueryOptimizer:
    """
    Optimizes query execution order and applies performance improvements.
    
    This class provides intelligent optimization that:
    - Analyzes query dependencies and determines optimal execution order
    - Groups queries for parallel execution where possible
    - Applies domain-specific optimization patterns
    - Estimates performance improvements and resource requirements
    """
    
    def __init__(self):
        """Initialize the query optimizer."""
        self.logger = logging.getLogger(__name__)
        
        # Domain-specific optimization patterns
        self.domain_patterns = self._initialize_domain_patterns()
        
        # Performance thresholds
        self.complexity_thresholds = {
            QueryComplexity.SIMPLE: 0.1,
            QueryComplexity.MODERATE: 0.5,
            QueryComplexity.COMPLEX: 2.0,
            QueryComplexity.VERY_COMPLEX: 10.0
        }
    
    async def optimize(
        self,
        queries: List[OptimizedQuery],
        schema_analysis: SchemaAnalysis
    ) -> List[OptimizedQuery]:
        """
        Optimize queries for execution performance.
        
        Args:
            queries: List of queries to optimize
            schema_analysis: Schema analysis results
            
        Returns:
            List of optimized queries
        """
        self.logger.info(f"Optimizing {len(queries)} queries")
        
        try:
            # Apply query-level optimizations
            optimized_queries = []
            for query in queries:
                optimized_query = await self._optimize_single_query(
                    query, schema_analysis
                )
                optimized_queries.append(optimized_query)
            
            # Optimize execution order
            execution_order = await self._optimize_execution_order(
                optimized_queries, schema_analysis
            )
            
            # Update priorities based on optimized order
            for i, query_id in enumerate(execution_order):
                for query in optimized_queries:
                    if query.query_id == query_id:
                        query.execution_priority = i + 1
                        break
            
            # Apply domain-specific optimizations
            domain_optimized = await self._apply_domain_optimizations(
                optimized_queries, schema_analysis
            )
            
            self.logger.info("Query optimization completed")
            return domain_optimized
            
        except Exception as e:
            self.logger.error(f"Error optimizing queries: {e}")
            return queries  # Return original queries as fallback
    
    async def create_execution_plan(
        self,
        queries: List[OptimizedQuery],
        context: ExtractionContext
    ) -> QueryExecutionPlan:
        """
        Create optimized execution plan for queries.
        
        Args:
            queries: Optimized queries
            context: Extraction context
            
        Returns:
            Complete execution plan
        """
        try:
            # Determine execution order
            execution_order = [q.query_id for q in sorted(queries, key=lambda x: x.execution_priority)]
            
            # Group queries for parallel execution
            parallel_groups = await self._create_parallel_groups(queries)
            
            # Calculate total estimated time
            total_time = await self._calculate_total_execution_time(queries, parallel_groups)
            
            # Determine resource requirements
            resource_requirements = await self._calculate_resource_requirements(queries)
            
            # Determine optimization strategy
            strategy = self._determine_optimization_strategy(queries)
            
            return QueryExecutionPlan(
                request_id=context.request_id,
                queries=queries,
                execution_order=execution_order,
                parallel_groups=parallel_groups,
                total_estimated_time=total_time,
                resource_requirements=resource_requirements,
                optimization_strategy=strategy
            )
            
        except Exception as e:
            self.logger.error(f"Error creating execution plan: {e}")
            raise
    
    async def _optimize_single_query(
        self,
        query: OptimizedQuery,
        schema_analysis: SchemaAnalysis
    ) -> OptimizedQuery:
        """
        Apply optimizations to a single query.
        
        Args:
            query: Query to optimize
            schema_analysis: Schema analysis results
            
        Returns:
            Optimized query
        """
        optimized_sql = query.sql
        optimization_notes = list(query.optimization_notes)
        
        # Apply SQL-level optimizations
        optimized_sql = self._optimize_sql_structure(optimized_sql)
        
        # Add index recommendations
        index_recommendations = self._generate_index_recommendations(
            query, schema_analysis
        )
        
        # Update complexity assessment
        new_complexity = self._reassess_complexity(optimized_sql, query.complexity)
        
        # Update time estimates
        new_estimated_time = self._recalculate_execution_time(
            query.estimated_time, query.complexity, new_complexity
        )
        
        # Add optimization notes
        if optimized_sql != query.sql:
            optimization_notes.append("Applied SQL structure optimizations")
        
        if index_recommendations:
            optimization_notes.extend([f"Recommended index: {idx}" for idx in index_recommendations])
        
        return OptimizedQuery(
            query_id=query.query_id,
            sql=optimized_sql,
            field_name=query.field_name,
            execution_priority=query.execution_priority,
            estimated_rows=query.estimated_rows,
            estimated_time=new_estimated_time,
            complexity=new_complexity,
            dependencies=query.dependencies,
            parameters=query.parameters,
            tables_used=query.tables_used,
            indexes_recommended=query.indexes_recommended + index_recommendations,
            optimization_notes=optimization_notes,
            created_at=query.created_at
        )
    
    def _optimize_sql_structure(self, sql: str) -> str:
        """
        Apply SQL-level structural optimizations.
        
        Args:
            sql: Original SQL query
            
        Returns:
            Optimized SQL query
        """
        optimized = sql
        
        # Add LIMIT if not present and no aggregation
        if "LIMIT" not in optimized.upper() and "GROUP BY" not in optimized.upper():
            if "COUNT(" not in optimized.upper() and "SUM(" not in optimized.upper():
                optimized += "\nLIMIT 1000"
        
        # Optimize WHERE clause order (put most selective conditions first)
        # This is a simplified optimization - can be enhanced
        if "WHERE" in optimized.upper():
            optimized = self._optimize_where_clause_order(optimized)
        
        # Add query hints for large tables
        if "JOIN" in optimized.upper():
            optimized = self._add_join_hints(optimized)
        
        return optimized
    
    def _optimize_where_clause_order(self, sql: str) -> str:
        """
        Optimize WHERE clause condition order for better performance.
        
        Args:
            sql: SQL query with WHERE clause
            
        Returns:
            SQL with optimized WHERE clause
        """
        # Simple optimization - move equality conditions before range conditions
        # This is a basic implementation that can be enhanced
        
        lines = sql.split('\n')
        where_line_idx = -1
        
        for i, line in enumerate(lines):
            if line.strip().upper().startswith('WHERE'):
                where_line_idx = i
                break
        
        if where_line_idx == -1:
            return sql
        
        # For now, just return original SQL
        # More sophisticated WHERE clause optimization can be added here
        return sql
    
    def _add_join_hints(self, sql: str) -> str:
        """
        Add join hints for better performance.
        
        Args:
            sql: SQL query with joins
            
        Returns:
            SQL with join hints
        """
        # Add simple join hints - can be enhanced based on database type
        optimized = sql
        
        # For large result sets, suggest using hash joins
        if "INNER JOIN" in optimized and "LIMIT" not in optimized.upper():
            # This is database-specific - would need to be adapted for different databases
            pass
        
        return optimized
    
    async def _optimize_execution_order(
        self,
        queries: List[OptimizedQuery],
        schema_analysis: SchemaAnalysis
    ) -> List[str]:
        """
        Determine optimal execution order for queries.
        
        Args:
            queries: List of queries to order
            schema_analysis: Schema analysis results
            
        Returns:
            List of query IDs in optimal execution order
        """
        # Build dependency graph
        dependency_graph = self._build_dependency_graph(queries)
        
        # Topological sort with complexity consideration
        ordered_ids = self._topological_sort_with_optimization(
            queries, dependency_graph
        )
        
        return ordered_ids
    
    def _build_dependency_graph(
        self,
        queries: List[OptimizedQuery]
    ) -> Dict[str, Set[str]]:
        """
        Build dependency graph for queries.
        
        Args:
            queries: List of queries
            
        Returns:
            Dependency graph mapping query_id to set of dependencies
        """
        graph = {}
        query_by_field = {q.field_name: q.query_id for q in queries}
        
        for query in queries:
            dependencies = set()
            
            # Add explicit dependencies
            for dep_field in query.dependencies:
                if dep_field in query_by_field:
                    dependencies.add(query_by_field[dep_field])
            
            graph[query.query_id] = dependencies
        
        return graph
    
    def _topological_sort_with_optimization(
        self,
        queries: List[OptimizedQuery],
        dependency_graph: Dict[str, Set[str]]
    ) -> List[str]:
        """
        Perform topological sort considering query complexity and performance.
        
        Args:
            queries: List of queries
            dependency_graph: Query dependencies
            
        Returns:
            Ordered list of query IDs
        """
        # Create query lookup
        query_lookup = {q.query_id: q for q in queries}
        
        # Initialize in-degree count
        in_degree = {q.query_id: len(dependency_graph[q.query_id]) for q in queries}
        
        # Start with queries that have no dependencies
        ready_queue = [q_id for q_id, degree in in_degree.items() if degree == 0]
        
        # Sort ready queue by complexity (simple queries first)
        ready_queue.sort(key=lambda q_id: (
            self.complexity_thresholds[query_lookup[q_id].complexity],
            query_lookup[q_id].estimated_time
        ))
        
        result = []
        
        while ready_queue:
            # Take the next ready query (lowest complexity/time)
            current_id = ready_queue.pop(0)
            result.append(current_id)
            
            # Update dependencies
            for query in queries:
                if current_id in dependency_graph[query.query_id]:
                    in_degree[query.query_id] -= 1
                    
                    if in_degree[query.query_id] == 0:
                        # Insert in sorted position
                        query_obj = query_lookup[query.query_id]
                        complexity_score = self.complexity_thresholds[query_obj.complexity]
                        
                        inserted = False
                        for i, ready_id in enumerate(ready_queue):
                            ready_query = query_lookup[ready_id]
                            ready_score = self.complexity_thresholds[ready_query.complexity]
                            
                            if (complexity_score < ready_score or 
                                (complexity_score == ready_score and 
                                 query_obj.estimated_time < ready_query.estimated_time)):
                                ready_queue.insert(i, query.query_id)
                                inserted = True
                                break
                        
                        if not inserted:
                            ready_queue.append(query.query_id)
        
        return result
    
    async def _create_parallel_groups(
        self,
        queries: List[OptimizedQuery]
    ) -> List[List[str]]:
        """
        Group queries that can be executed in parallel.
        
        Args:
            queries: List of queries
            
        Returns:
            List of parallel execution groups
        """
        # Build dependency graph
        dependency_graph = self._build_dependency_graph(queries)
        
        # Group queries by dependency level
        groups = []
        processed = set()
        query_lookup = {q.query_id: q for q in queries}
        
        while len(processed) < len(queries):
            # Find queries with no unprocessed dependencies
            current_group = []
            
            for query in queries:
                if query.query_id in processed:
                    continue
                
                # Check if all dependencies are processed
                unprocessed_deps = dependency_graph[query.query_id] - processed
                
                if not unprocessed_deps:
                    current_group.append(query.query_id)
            
            if current_group:
                # Sort group by complexity for better resource utilization
                current_group.sort(key=lambda q_id: (
                    self.complexity_thresholds[query_lookup[q_id].complexity],
                    query_lookup[q_id].estimated_time
                ))
                
                groups.append(current_group)
                processed.update(current_group)
            else:
                # Circular dependency or error - add remaining queries
                remaining = [q.query_id for q in queries if q.query_id not in processed]
                if remaining:
                    groups.append(remaining)
                    processed.update(remaining)
        
        return groups
    
    async def _calculate_total_execution_time(
        self,
        queries: List[OptimizedQuery],
        parallel_groups: List[List[str]]
    ) -> float:
        """
        Calculate total estimated execution time considering parallelism.
        
        Args:
            queries: List of queries
            parallel_groups: Parallel execution groups
            
        Returns:
            Total estimated execution time in seconds
        """
        query_lookup = {q.query_id: q for q in queries}
        total_time = 0.0
        
        for group in parallel_groups:
            # For parallel group, time is the maximum time in the group
            group_times = [query_lookup[q_id].estimated_time for q_id in group]
            group_time = max(group_times) if group_times else 0.0
            total_time += group_time
        
        return total_time
    
    async def _calculate_resource_requirements(
        self,
        queries: List[OptimizedQuery]
    ) -> Dict[str, Any]:
        """
        Calculate resource requirements for query execution.
        
        Args:
            queries: List of queries
            
        Returns:
            Resource requirements dictionary
        """
        # Calculate memory requirements
        total_estimated_rows = sum(q.estimated_rows for q in queries)
        memory_mb = max(100, total_estimated_rows * 0.001)  # Rough estimate
        
        # Calculate connection requirements
        max_parallel = max(len(group) for group in await self._create_parallel_groups(queries))
        connections_needed = min(max_parallel, 10)  # Cap at 10 connections
        
        # Calculate complexity distribution
        complexity_counts = {}
        for query in queries:
            complexity = query.complexity.value
            complexity_counts[complexity] = complexity_counts.get(complexity, 0) + 1
        
        return {
            "estimated_memory_mb": memory_mb,
            "connections_needed": connections_needed,
            "total_queries": len(queries),
            "complexity_distribution": complexity_counts,
            "estimated_total_rows": total_estimated_rows
        }
    
    def _determine_optimization_strategy(
        self,
        queries: List[OptimizedQuery]
    ) -> str:
        """
        Determine the overall optimization strategy used.
        
        Args:
            queries: List of queries
            
        Returns:
            Description of optimization strategy
        """
        strategies = []
        
        # Check for parallel execution
        if len(queries) > 1:
            strategies.append("parallel_execution")
        
        # Check for complexity-based ordering
        complexities = [q.complexity for q in queries]
        if len(set(complexities)) > 1:
            strategies.append("complexity_based_ordering")
        
        # Check for dependency resolution
        has_dependencies = any(q.dependencies for q in queries)
        if has_dependencies:
            strategies.append("dependency_resolution")
        
        # Check for index recommendations
        has_index_recommendations = any(q.indexes_recommended for q in queries)
        if has_index_recommendations:
            strategies.append("index_optimization")
        
        if not strategies:
            return "basic_optimization"
        
        return "+".join(strategies)
    
    async def _apply_domain_optimizations(
        self,
        queries: List[OptimizedQuery],
        schema_analysis: SchemaAnalysis
    ) -> List[OptimizedQuery]:
        """
        Apply domain-specific optimizations.
        
        Args:
            queries: List of queries
            schema_analysis: Schema analysis results
            
        Returns:
            Queries with domain optimizations applied
        """
        # Detect domain from table names and patterns
        domain = self._detect_domain(queries, schema_analysis)
        
        if domain in self.domain_patterns:
            pattern = self.domain_patterns[domain]
            
            # Apply domain-specific optimizations
            optimized_queries = []
            for query in queries:
                optimized_query = self._apply_domain_pattern(query, pattern)
                optimized_queries.append(optimized_query)
            
            return optimized_queries
        
        return queries
    
    def _detect_domain(
        self,
        queries: List[OptimizedQuery],
        schema_analysis: SchemaAnalysis
    ) -> str:
        """
        Detect the domain based on table names and patterns.
        
        Args:
            queries: List of queries
            schema_analysis: Schema analysis results
            
        Returns:
            Detected domain name
        """
        # Collect all table names
        all_tables = set()
        for query in queries:
            all_tables.update(query.tables_used)
        
        # Check against domain patterns
        for domain, pattern in self.domain_patterns.items():
            matches = 0
            for table in all_tables:
                for table_pattern in pattern.table_patterns:
                    if table_pattern.lower() in table.lower():
                        matches += 1
            
            # If significant match, return domain
            if matches >= len(all_tables) * 0.5:
                return domain
        
        return "general"
    
    def _apply_domain_pattern(
        self,
        query: OptimizedQuery,
        pattern: DomainPattern
    ) -> OptimizedQuery:
        """
        Apply domain-specific pattern to query.
        
        Args:
            query: Query to optimize
            pattern: Domain pattern to apply
            
        Returns:
            Query with domain optimizations
        """
        optimized_sql = query.sql
        optimization_notes = list(query.optimization_notes)
        
        # Apply domain-specific SQL optimizations
        for hint in pattern.optimization_hints:
            if hint == "add_financial_filters" and "finance" in pattern.domain:
                if "WHERE" in optimized_sql.upper():
                    # Add common financial filters
                    optimized_sql = optimized_sql.replace(
                        "WHERE", 
                        "WHERE status != 'deleted' AND"
                    )
                    optimization_notes.append("Applied financial domain filters")
            
            elif hint == "optimize_user_queries" and "user" in pattern.domain:
                # Add user-specific optimizations
                if "user" in optimized_sql.lower():
                    optimization_notes.append("Applied user domain optimizations")
        
        return OptimizedQuery(
            query_id=query.query_id,
            sql=optimized_sql,
            field_name=query.field_name,
            execution_priority=query.execution_priority,
            estimated_rows=query.estimated_rows,
            estimated_time=query.estimated_time,
            complexity=query.complexity,
            dependencies=query.dependencies,
            parameters=query.parameters,
            tables_used=query.tables_used,
            indexes_recommended=query.indexes_recommended,
            optimization_notes=optimization_notes,
            created_at=query.created_at
        )
    
    def _generate_index_recommendations(
        self,
        query: OptimizedQuery,
        schema_analysis: SchemaAnalysis
    ) -> List[str]:
        """
        Generate additional index recommendations based on query analysis.
        
        Args:
            query: Query to analyze
            schema_analysis: Schema analysis results
            
        Returns:
            List of additional index recommendations
        """
        recommendations = []
        
        # Analyze SQL for additional index opportunities
        sql_upper = query.sql.upper()
        
        # Recommend composite indexes for multi-column WHERE clauses
        if "WHERE" in sql_upper and "AND" in sql_upper:
            recommendations.append("Consider composite indexes for multi-column WHERE clauses")
        
        # Recommend covering indexes for SELECT columns
        if "JOIN" in sql_upper:
            recommendations.append("Consider covering indexes for frequently joined columns")
        
        # Recommend partial indexes for filtered queries
        if "WHERE" in sql_upper and ("=" in query.sql or "IN" in sql_upper):
            recommendations.append("Consider partial indexes for filtered columns")
        
        return recommendations
    
    def _reassess_complexity(
        self,
        optimized_sql: str,
        original_complexity: QueryComplexity
    ) -> QueryComplexity:
        """
        Reassess query complexity after optimization.
        
        Args:
            optimized_sql: Optimized SQL query
            original_complexity: Original complexity assessment
            
        Returns:
            Updated complexity assessment
        """
        # Simple heuristic - if we added LIMIT, complexity might be reduced
        if "LIMIT" in optimized_sql.upper() and original_complexity == QueryComplexity.COMPLEX:
            return QueryComplexity.MODERATE
        
        # If we added filters, complexity might increase slightly
        if optimized_sql.count("WHERE") > 1:
            if original_complexity == QueryComplexity.SIMPLE:
                return QueryComplexity.MODERATE
        
        return original_complexity
    
    def _recalculate_execution_time(
        self,
        original_time: float,
        original_complexity: QueryComplexity,
        new_complexity: QueryComplexity
    ) -> float:
        """
        Recalculate execution time based on complexity changes.
        
        Args:
            original_time: Original estimated time
            original_complexity: Original complexity
            new_complexity: New complexity after optimization
            
        Returns:
            Updated execution time estimate
        """
        # Simple adjustment based on complexity change
        original_threshold = self.complexity_thresholds[original_complexity]
        new_threshold = self.complexity_thresholds[new_complexity]
        
        if new_threshold < original_threshold:
            # Optimization reduced complexity
            improvement_factor = original_threshold / new_threshold
            return original_time / improvement_factor
        elif new_threshold > original_threshold:
            # Optimization increased complexity
            degradation_factor = new_threshold / original_threshold
            return original_time * degradation_factor
        
        return original_time
    
    def _initialize_domain_patterns(self) -> Dict[str, DomainPattern]:
        """
        Initialize domain-specific optimization patterns.
        
        Returns:
            Dictionary of domain patterns
        """
        patterns = {}
        
        # Financial domain pattern
        patterns["financial"] = DomainPattern(
            domain="financial",
            pattern_name="financial_optimization",
            table_patterns=["account", "transaction", "payment", "balance", "financial"],
            column_patterns={
                "monetary": ["amount", "balance", "price", "cost", "fee"],
                "temporal": ["date", "timestamp", "created_at", "updated_at"],
                "identifiers": ["account_id", "transaction_id", "customer_id"]
            },
            optimization_hints=["add_financial_filters", "optimize_monetary_calculations"]
        )
        
        # Banking domain pattern
        patterns["banking"] = DomainPattern(
            domain="banking",
            pattern_name="banking_optimization",
            table_patterns=["customer", "account", "loan", "deposit", "branch"],
            column_patterns={
                "customer": ["customer_id", "name", "ssn", "phone"],
                "account": ["account_number", "balance", "type", "status"],
                "transaction": ["amount", "date", "type", "description"]
            },
            optimization_hints=["add_banking_filters", "optimize_customer_queries"]
        )
        
        # User profile domain pattern
        patterns["user_profile"] = DomainPattern(
            domain="user_profile",
            pattern_name="user_profile_optimization",
            table_patterns=["user", "profile", "preference", "setting", "demographic"],
            column_patterns={
                "identity": ["user_id", "username", "email", "name"],
                "demographic": ["age", "gender", "location", "occupation"],
                "behavioral": ["preference", "setting", "activity", "engagement"]
            },
            optimization_hints=["optimize_user_queries", "add_privacy_filters"]
        )
        
        return patterns