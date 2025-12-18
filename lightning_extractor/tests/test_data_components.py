"""
Simple tests for data extraction components without external dependencies.

Tests the core functionality without requiring Redis or other external services.
"""

import asyncio
import pytest
import tempfile
import os
from datetime import datetime

from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, PerformanceRequirements
)
from lightning_extractor.query.models import OptimizedQuery, QueryComplexity
from lightning_extractor.data.pool import ConnectionConfig, ConnectionPool
from lightning_extractor.data.streamer import StreamConfig, ResultStreamer
from lightning_extractor.data.metrics import MetricsCollector


class TestConnectionPool:
    """Test connection pool functionality."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary SQLite database for testing."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        # Create test table
        import sqlite3
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE test_data (
                id INTEGER PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        
        cursor.execute("INSERT INTO test_data (id, value) VALUES (1, 'test')")
        conn.commit()
        conn.close()
        
        yield db_path
        os.unlink(db_path)
    
    @pytest.mark.asyncio
    async def test_connection_pool_creation(self, temp_db):
        """Test connection pool creation and basic operations."""
        config = ConnectionConfig(
            connection_type="sqlite",
            connection_string=f"sqlite://{temp_db}",
            pool_size=3,
            min_connections=1
        )
        
        pool = ConnectionPool(config)
        
        try:
            # Test acquiring connection
            async with pool.acquire() as conn:
                result = await conn.execute("SELECT value FROM test_data WHERE id = 1")
                assert result is not None
                assert len(result) == 1
                assert result[0]['value'] == 'test'
            
            # Test pool stats
            stats = pool.get_stats()
            assert stats['connection_stats']['total_connections'] >= 1
            assert stats['connection_stats']['pool_size_limit'] == 3
            
        finally:
            await pool.close()


class TestResultStreamer:
    """Test result streamer functionality."""
    
    @pytest.mark.asyncio
    async def test_stream_creation(self):
        """Test basic stream creation."""
        config = StreamConfig(
            max_concurrent_streams=5,
            stream_timeout=30
        )
        
        streamer = ResultStreamer(config)
        
        # Test metrics
        metrics = streamer.get_metrics()
        assert metrics.total_streams == 0
        assert metrics.active_streams == 0
    
    @pytest.mark.asyncio
    async def test_single_result_streaming(self):
        """Test streaming a single result."""
        from lightning_extractor.core.models import FieldResult
        
        config = StreamConfig(stream_timeout=30)
        streamer = ResultStreamer(config)
        
        # Create a future that resolves to a result
        future = asyncio.Future()
        result = FieldResult(
            field_name="test_field",
            data="test_value",
            confidence=0.9,
            source="test"
        )
        future.set_result(result)
        
        # Stream the result
        results = []
        async for streamed_result in streamer.stream_single_result(future):
            results.append(streamed_result)
        
        assert len(results) == 1
        assert results[0].field_name == "test_field"
        assert results[0].data == "test_value"


class TestMetricsCollector:
    """Test metrics collection functionality."""
    
    def test_metrics_collector_creation(self):
        """Test metrics collector creation."""
        collector = MetricsCollector(collection_interval=1.0)
        
        try:
            # Test initial state
            metrics = collector.get_current_metrics()
            assert metrics['total_queries'] == 0
            assert metrics['active_queries'] == 0
            
            # Test recording query execution
            collector.record_query_execution(
                query_id="test_query",
                field_name="test_field",
                execution_time=0.5,
                rows_returned=10,
                complexity="simple"
            )
            
            # Check updated metrics
            updated_metrics = collector.get_current_metrics()
            assert updated_metrics['total_queries'] == 1
            
            # Test query history
            history = collector.get_query_metrics_history()
            assert len(history) == 1
            assert history[0].query_id == "test_query"
            assert history[0].execution_time == 0.5
            
        finally:
            collector.stop_collection()
    
    def test_active_query_tracking(self):
        """Test active query counter."""
        collector = MetricsCollector(collection_interval=1.0)
        
        try:
            # Test increment/decrement
            collector.increment_active_queries()
            collector.increment_active_queries()
            
            metrics = collector.get_current_metrics()
            assert metrics['active_queries'] == 2
            
            collector.decrement_active_queries()
            
            metrics = collector.get_current_metrics()
            assert metrics['active_queries'] == 1
            
        finally:
            collector.stop_collection()


if __name__ == "__main__":
    pytest.main([__file__])