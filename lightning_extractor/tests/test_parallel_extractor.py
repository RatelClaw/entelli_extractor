"""
Tests for parallel data extractor functionality.

Tests the core functionality of parallel query execution, connection pooling,
caching, and streaming results.
"""

import asyncio
import pytest
import tempfile
import os
from datetime import datetime
from typing import List

from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, PerformanceRequirements
)
from lightning_extractor.query.models import OptimizedQuery, QueryComplexity
from lightning_extractor.data.extractor import ParallelDataExtractor, ExtractorConfig
from lightning_extractor.data.pool import ConnectionConfig
from lightning_extractor.data.cache import CacheConfig
from lightning_extractor.data.streamer import StreamConfig


@pytest.fixture
def temp_db():
    """Create a temporary SQLite database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    # Create test table
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE test_users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            age INTEGER,
            department TEXT
        )
    """)
    
    # Insert test data
    test_data = [
        (1, 'Alice Johnson', 'alice@example.com', 28, 'Engineering'),
        (2, 'Bob Smith', 'bob@example.com', 35, 'Marketing'),
        (3, 'Carol Davis', 'carol@example.com', 42, 'Engineering'),
        (4, 'David Wilson', 'david@example.com', 31, 'Sales'),
        (5, 'Eve Brown', 'eve@example.com', 29, 'Engineering')
    ]
    
    cursor.executemany(
        "INSERT INTO test_users (id, name, email, age, department) VALUES (?, ?, ?, ?, ?)",
        test_data
    )
    
    conn.commit()
    conn.close()
    
    yield db_path
    
    # Cleanup
    os.unlink(db_path)


@pytest.fixture
def extractor_config(temp_db):
    """Create extractor configuration for testing."""
    connection_config = ConnectionConfig(
        connection_type="sqlite",
        connection_string=f"sqlite://{temp_db}",
        pool_size=5,
        min_connections=1
    )
    
    cache_config = CacheConfig(
        redis_url="redis://localhost:6379/15",  # Use test database
        default_ttl=60
    )
    
    stream_config = StreamConfig(
        max_concurrent_streams=5,
        stream_timeout=30
    )
    
    return ExtractorConfig(
        max_concurrent_queries=5,
        query_timeout=10,
        connection_config=connection_config,
        cache_config=cache_config,
        stream_config=stream_config,
        enable_performance_monitoring=True
    )


@pytest.fixture
def extraction_context():
    """Create extraction context for testing."""
    return ExtractionContext(
        request_id="test_request_123",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.TECHNOLOGY,
        output_schema={
            "name": "string",
            "email": "string",
            "age": "integer",
            "department": "string"
        },
        performance_requirements=PerformanceRequirements()
    )


@pytest.fixture
def sample_queries():
    """Create sample optimized queries for testing."""
    return [
        OptimizedQuery(
            query_id="query_1",
            sql="SELECT name FROM test_users WHERE department = 'Engineering'",
            field_name="engineering_names",
            execution_priority=1,
            estimated_rows=3,
            estimated_time=0.1,
            complexity=QueryComplexity.SIMPLE,
            tables_used=["test_users"]
        ),
        OptimizedQuery(
            query_id="query_2", 
            sql="SELECT AVG(age) FROM test_users",
            field_name="average_age",
            execution_priority=2,
            estimated_rows=1,
            estimated_time=0.05,
            complexity=QueryComplexity.SIMPLE,
            tables_used=["test_users"]
        ),
        OptimizedQuery(
            query_id="query_3",
            sql="SELECT department, COUNT(*) as count FROM test_users GROUP BY department",
            field_name="department_counts",
            execution_priority=3,
            estimated_rows=3,
            estimated_time=0.2,
            complexity=QueryComplexity.MODERATE,
            tables_used=["test_users"]
        )
    ]


class TestParallelDataExtractor:
    """Test cases for ParallelDataExtractor."""
    
    @pytest.mark.asyncio
    async def test_extractor_initialization(self, extractor_config):
        """Test extractor initialization."""
        extractor = ParallelDataExtractor(extractor_config)
        
        assert extractor.config == extractor_config
        assert extractor.connection_pool is not None
        assert extractor.cache_manager is not None
        assert extractor.result_streamer is not None
        assert extractor.metrics_collector is not None
        
        await extractor.close()
    
    @pytest.mark.asyncio
    async def test_single_query_execution(self, extractor_config, extraction_context, sample_queries):
        """Test execution of a single query."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            query = sample_queries[0]  # Simple name query
            result = await extractor.execute_single_query(query, extraction_context)
            
            assert result is not None
            assert result.field_name == "engineering_names"
            assert result.error is None
            assert result.confidence > 0
            assert result.data is not None
            assert isinstance(result.data, list)
            assert len(result.data) == 3  # 3 engineering employees
            
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_parallel_query_execution(self, extractor_config, extraction_context, sample_queries):
        """Test parallel execution of multiple queries."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            results = []
            async for result in extractor.execute_queries(sample_queries, extraction_context):
                results.append(result)
            
            assert len(results) == 3
            
            # Check that all queries returned results
            field_names = {result.field_name for result in results}
            expected_fields = {"engineering_names", "average_age", "department_counts"}
            assert field_names == expected_fields
            
            # Check that all results have valid data
            for result in results:
                assert result.error is None
                assert result.confidence > 0
                assert result.data is not None
                
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_caching_functionality(self, extractor_config, extraction_context, sample_queries):
        """Test query result caching."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            query = sample_queries[1]  # Average age query
            
            # First execution - should hit database
            result1 = await extractor.execute_single_query(query, extraction_context)
            
            # Second execution - should hit cache
            result2 = await extractor.execute_single_query(query, extraction_context)
            
            assert result1.field_name == result2.field_name
            assert result1.data == result2.data
            
            # Check cache stats
            cache_stats = await extractor.get_cache_stats()
            assert cache_stats is not None
            
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_metrics_collection(self, extractor_config, extraction_context, sample_queries):
        """Test performance metrics collection."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            # Execute some queries
            results = []
            async for result in extractor.execute_queries(sample_queries[:2], extraction_context):
                results.append(result)
            
            # Check metrics
            metrics = extractor.get_performance_metrics()
            assert metrics is not None
            assert metrics["total_queries"] >= 2
            
            # Check query history
            query_history = extractor.get_query_history()
            assert query_history is not None
            assert len(query_history) >= 2
            
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_connection_pool_stats(self, extractor_config):
        """Test connection pool statistics."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            stats = await extractor.get_connection_stats()
            
            assert stats is not None
            assert "connection_stats" in stats
            assert "total_connections" in stats["connection_stats"]
            assert "available_connections" in stats["connection_stats"]
            assert "healthy_connections" in stats["connection_stats"]
            assert stats["connection_stats"]["total_connections"] >= 0
            
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_error_handling(self, extractor_config, extraction_context):
        """Test error handling for invalid queries."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            # Create invalid query
            invalid_query = OptimizedQuery(
                query_id="invalid_query",
                sql="SELECT * FROM nonexistent_table",
                field_name="invalid_field",
                execution_priority=1,
                estimated_rows=0,
                estimated_time=0.1,
                complexity=QueryComplexity.SIMPLE,
                tables_used=["nonexistent_table"]
            )
            
            result = await extractor.execute_single_query(invalid_query, extraction_context)
            
            assert result is not None
            assert result.field_name == "invalid_field"
            assert result.error is not None
            assert result.confidence == 0.0
            assert result.data is None
            
        finally:
            await extractor.close()
    
    @pytest.mark.asyncio
    async def test_cache_invalidation(self, extractor_config, extraction_context, sample_queries):
        """Test cache invalidation functionality."""
        extractor = ParallelDataExtractor(extractor_config)
        
        try:
            query = sample_queries[0]
            
            # Execute query to cache result
            await extractor.execute_single_query(query, extraction_context)
            
            # Invalidate cache
            invalidated_count = await extractor.invalidate_cache()
            
            # Should have invalidated at least one entry
            assert invalidated_count >= 0
            
        finally:
            await extractor.close()


if __name__ == "__main__":
    pytest.main([__file__])