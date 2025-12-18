"""
Tests for the dynamic query generator and optimization components.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime

from src.lightning_extractor.query.generator import DynamicQueryGenerator
from src.lightning_extractor.query.optimizer import QueryOptimizer
from src.lightning_extractor.query.analyzer import JoinAnalyzer
from src.lightning_extractor.query.models import (
    OptimizedQuery, QueryComplexity, JoinStrategy, JoinCondition, JoinType
)
from src.lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, PerformanceRequirements
)
from src.lightning_extractor.schema.models import (
    SchemaAnalysis, ScoredColumn, TableAnalysis, TableSchema, ColumnInfo, 
    DataType, UnifiedSchema, ExtractionStrategy
)


@pytest.fixture
def sample_extraction_context():
    """Create a sample extraction context for testing."""
    return ExtractionContext(
        request_id="test-123",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.FINANCE,
        instructions="Extract user demographic data",
        output_schema={
            "user_name": {"type": "string", "required": True},
            "age": {"type": "integer", "required": True},
            "balance": {"type": "float", "required": False}
        },
        optional_schema={
            "phone": {"type": "string", "required": False}
        },
        performance_requirements=PerformanceRequirements()
    )


@pytest.fixture
def sample_schema_analysis():
    """Create a sample schema analysis for testing."""
    # Create sample column info
    user_id_col = ColumnInfo(
        name="user_id",
        data_type=DataType.INTEGER,
        nullable=False,
        unique_values=1000,
        sample_values=[1, 2, 3],
        total_count=1000
    )
    
    name_col = ColumnInfo(
        name="name",
        data_type=DataType.STRING,
        nullable=False,
        unique_values=950,
        sample_values=["John", "Jane", "Bob"],
        total_count=1000
    )
    
    age_col = ColumnInfo(
        name="age",
        data_type=DataType.INTEGER,
        nullable=True,
        unique_values=50,
        sample_values=[25, 30, 35],
        total_count=1000,
        null_count=10
    )
    
    # Create table schema
    users_table = TableSchema(
        name="users",
        source_id="db1",
        columns=[user_id_col, name_col, age_col],
        row_count=1000,
        sample_data={"user_id": [1, 2, 3], "name": ["John", "Jane", "Bob"], "age": [25, 30, 35]}
    )
    
    # Create table analysis
    users_analysis = TableAnalysis(
        table_schema=users_table,
        relevant_columns=[],
        quality_score=0.9,
        completeness=0.95,
        consistency=0.9,
        extraction_potential=0.85
    )
    
    # Create scored columns
    scored_columns = [
        ScoredColumn(
            table_name="users",
            column_info=name_col,
            relevance_score=0.9,
            intent_alignment=0.8,
            sector_relevance=0.7,
            output_mapping="user_name",
            confidence=0.85,
            reasoning="Name column directly maps to user_name output"
        ),
        ScoredColumn(
            table_name="users",
            column_info=age_col,
            relevance_score=0.8,
            intent_alignment=0.9,
            sector_relevance=0.6,
            output_mapping="age",
            confidence=0.8,
            reasoning="Age column maps to age output"
        )
    ]
    
    # Create unified schema
    unified_schema = UnifiedSchema(
        output_fields={"user_name": name_col, "age": age_col},
        source_mappings={"user_name": ["users.name"], "age": ["users.age"]},
        resolved_conflicts=[],
        unresolved_conflicts=[],
        confidence=0.85
    )
    
    # Create extraction strategy
    extraction_strategy = ExtractionStrategy(
        priority_fields=["user_name", "age"],
        optional_fields=["phone"],
        join_requirements={},
        filtering_conditions={},
        aggregation_rules={},
        transformation_rules={},
        estimated_complexity=0.3,
        estimated_time=1.5
    )
    
    return SchemaAnalysis(
        request_id="test-123",
        tables=[users_analysis],
        scored_columns=scored_columns,
        unified_schema=unified_schema,
        extraction_strategy=extraction_strategy,
        overall_confidence=0.85
    )


@pytest.fixture
def query_optimizer():
    """Create a query optimizer instance."""
    return QueryOptimizer()


@pytest.fixture
def join_analyzer():
    """Create a join analyzer instance."""
    return JoinAnalyzer()


@pytest.fixture
def query_generator(query_optimizer, join_analyzer):
    """Create a dynamic query generator instance."""
    return DynamicQueryGenerator(query_optimizer, join_analyzer)


class TestDynamicQueryGenerator:
    """Test cases for DynamicQueryGenerator."""
    
    @pytest.mark.asyncio
    async def test_generate_queries_basic(self, query_generator, sample_schema_analysis, sample_extraction_context):
        """Test basic query generation."""
        queries = await query_generator.generate_queries(
            sample_schema_analysis, sample_extraction_context
        )
        
        # Debug: print field names to see what's being generated
        field_names = [q.field_name for q in queries]
        print(f"Generated field names: {field_names}")
        
        assert len(queries) >= 2  # At least user_name and age queries
        assert all(isinstance(q, OptimizedQuery) for q in queries)
        assert all(q.sql for q in queries)  # All queries should have SQL
        # Allow for additional fields that might be generated
        expected_fields = ["user_name", "age", "balance", "phone"]
        assert all(q.field_name in expected_fields for q in queries)
    
    @pytest.mark.asyncio
    async def test_single_table_query_generation(self, query_generator, sample_schema_analysis, sample_extraction_context):
        """Test generation of single table queries."""
        queries = await query_generator.generate_queries(
            sample_schema_analysis, sample_extraction_context
        )
        
        # Find the user_name query
        user_name_query = next((q for q in queries if q.field_name == "user_name"), None)
        assert user_name_query is not None
        
        # Check SQL structure
        assert "SELECT" in user_name_query.sql.upper()
        assert "FROM users" in user_name_query.sql
        assert "name" in user_name_query.sql
        
        # Check metadata
        assert user_name_query.complexity in [QueryComplexity.SIMPLE, QueryComplexity.MODERATE]
        assert user_name_query.estimated_time > 0
        assert "users" in user_name_query.tables_used
    
    def test_semantic_similarity_matching(self, query_generator):
        """Test semantic similarity matching for field names."""
        # Test exact match
        assert query_generator._is_semantically_similar("user_name", "user_name")
        
        # Test case insensitive
        assert query_generator._is_semantically_similar("User_Name", "user_name")
        
        # Test underscore/dash variations
        assert query_generator._is_semantically_similar("user-name", "user_name")
        
        # Test containment
        assert query_generator._is_semantically_similar("name", "user_name")
        assert query_generator._is_semantically_similar("user_name", "name")
        
        # Test ID patterns
        assert query_generator._is_semantically_similar("user", "userid")
        assert query_generator._is_semantically_similar("user", "user_id")
        
        # Test non-matches
        assert not query_generator._is_semantically_similar("age", "balance")
        assert not query_generator._is_semantically_similar("name", "phone")


class TestQueryOptimizer:
    """Test cases for QueryOptimizer."""
    
    @pytest.mark.asyncio
    async def test_optimize_queries_basic(self, query_optimizer, sample_schema_analysis):
        """Test basic query optimization."""
        # Create sample queries
        queries = [
            OptimizedQuery(
                query_id="q1",
                sql="SELECT name FROM users",
                field_name="user_name",
                execution_priority=1,
                estimated_rows=1000,
                estimated_time=0.5,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["users"],
                dependencies=[]
            ),
            OptimizedQuery(
                query_id="q2",
                sql="SELECT age FROM users WHERE age > 18",
                field_name="age",
                execution_priority=2,
                estimated_rows=800,
                estimated_time=0.8,
                complexity=QueryComplexity.MODERATE,
                tables_used=["users"],
                dependencies=[]
            )
        ]
        
        optimized = await query_optimizer.optimize(queries, sample_schema_analysis)
        
        assert len(optimized) == 2
        assert all(isinstance(q, OptimizedQuery) for q in optimized)
        
        # Check that optimization was applied
        for original, optimized_query in zip(queries, optimized):
            # SQL might be modified
            assert optimized_query.query_id == original.query_id
            assert optimized_query.field_name == original.field_name
    
    @pytest.mark.asyncio
    async def test_execution_plan_creation(self, query_optimizer, sample_extraction_context):
        """Test execution plan creation."""
        queries = [
            OptimizedQuery(
                query_id="q1",
                sql="SELECT name FROM users",
                field_name="user_name",
                execution_priority=1,
                estimated_rows=1000,
                estimated_time=0.5,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["users"],
                dependencies=[]
            ),
            OptimizedQuery(
                query_id="q2",
                sql="SELECT age FROM users",
                field_name="age",
                execution_priority=2,
                estimated_rows=1000,
                estimated_time=0.3,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["users"],
                dependencies=["user_name"]  # Depends on q1
            )
        ]
        
        plan = await query_optimizer.create_execution_plan(queries, sample_extraction_context)
        
        assert plan.request_id == sample_extraction_context.request_id
        assert len(plan.queries) == 2
        assert len(plan.execution_order) == 2
        assert len(plan.parallel_groups) >= 1
        assert plan.total_estimated_time > 0
        assert "connections_needed" in plan.resource_requirements
    
    def test_dependency_graph_building(self, query_optimizer):
        """Test dependency graph construction."""
        queries = [
            OptimizedQuery(
                query_id="q1",
                sql="SELECT name FROM users",
                field_name="user_name",
                execution_priority=1,
                estimated_rows=1000,
                estimated_time=0.5,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["users"],
                dependencies=[]
            ),
            OptimizedQuery(
                query_id="q2",
                sql="SELECT age FROM users",
                field_name="age",
                execution_priority=2,
                estimated_rows=1000,
                estimated_time=0.3,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["users"],
                dependencies=["user_name"]
            )
        ]
        
        graph = query_optimizer._build_dependency_graph(queries)
        
        assert "q1" in graph
        assert "q2" in graph
        assert len(graph["q1"]) == 0  # No dependencies
        assert len(graph["q2"]) == 1  # Depends on q1
        assert "q1" in graph["q2"]


class TestJoinAnalyzer:
    """Test cases for JoinAnalyzer."""
    
    @pytest.mark.asyncio
    async def test_single_table_analysis(self, join_analyzer, sample_schema_analysis):
        """Test join analysis for single table (no joins needed)."""
        # Create scored columns from single table
        scored_columns = [col for col in sample_schema_analysis.scored_columns if col.table_name == "users"]
        
        strategy = await join_analyzer.analyze_joins(scored_columns, sample_schema_analysis)
        
        assert len(strategy.tables) == 1
        assert strategy.tables[0] == "users"
        assert len(strategy.join_conditions) == 0
        assert strategy.complexity_score == 0.0
    
    def test_joinable_columns_detection(self, join_analyzer):
        """Test detection of joinable columns."""
        col1_info = ColumnInfo(
            name="user_id",
            data_type=DataType.INTEGER,
            nullable=False,
            unique_values=1000,
            sample_values=[1, 2, 3],
            total_count=1000
        )
        
        col2_info = ColumnInfo(
            name="id",
            data_type=DataType.INTEGER,
            nullable=False,
            unique_values=1000,
            sample_values=[1, 2, 3],
            total_count=1000
        )
        
        # Test compatible types and ID pattern
        assert join_analyzer._are_joinable_columns("user_id", col1_info, "id", col2_info)
        
        # Test incompatible types
        col3_info = ColumnInfo(
            name="id",
            data_type=DataType.STRING,
            nullable=False,
            unique_values=1000,
            sample_values=["a", "b", "c"],
            total_count=1000
        )
        
        assert not join_analyzer._are_joinable_columns("user_id", col1_info, "id", col3_info)
    
    def test_id_pattern_matching(self, join_analyzer):
        """Test ID pattern matching."""
        assert join_analyzer._matches_id_pattern("id")
        assert join_analyzer._matches_id_pattern("user_id")
        assert join_analyzer._matches_id_pattern("customer_key")
        assert join_analyzer._matches_id_pattern("account_id")
        
        assert not join_analyzer._matches_id_pattern("name")
        assert not join_analyzer._matches_id_pattern("age")
        assert not join_analyzer._matches_id_pattern("balance")
    
    def test_foreign_key_relationship_detection(self, join_analyzer):
        """Test foreign key relationship detection."""
        assert join_analyzer._is_foreign_key_relationship("user_id", "id")
        assert join_analyzer._is_foreign_key_relationship("customer_id", "id")
        assert join_analyzer._is_foreign_key_relationship("id", "user_id")
        
        assert not join_analyzer._is_foreign_key_relationship("name", "age")
        assert not join_analyzer._is_foreign_key_relationship("balance", "amount")


if __name__ == "__main__":
    pytest.main([__file__])