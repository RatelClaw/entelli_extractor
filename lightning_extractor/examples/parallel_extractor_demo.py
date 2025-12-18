"""
Demo of the parallel data extractor functionality.

This example demonstrates how to use the ParallelDataExtractor with connection pooling,
caching, and streaming results for high-performance data extraction.
"""

import asyncio
import tempfile
import os
import sqlite3
from datetime import datetime

from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, PerformanceRequirements
)
from lightning_extractor.query.models import OptimizedQuery, QueryComplexity
from lightning_extractor.data.extractor import ParallelDataExtractor, ExtractorConfig
from lightning_extractor.data.pool import ConnectionConfig
from lightning_extractor.data.cache import CacheConfig
from lightning_extractor.data.streamer import StreamConfig


async def create_sample_database():
    """Create a sample database with test data."""
    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    # Create tables and insert sample data
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            age INTEGER,
            department TEXT,
            salary REAL,
            hire_date TEXT
        )
    """)
    
    # Projects table
    cursor.execute("""
        CREATE TABLE projects (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT,
            budget REAL,
            status TEXT
        )
    """)
    
    # User-Project assignments
    cursor.execute("""
        CREATE TABLE user_projects (
            user_id INTEGER,
            project_id INTEGER,
            role TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    
    # Insert sample users
    users_data = [
        (1, 'Alice Johnson', 'alice@company.com', 28, 'Engineering', 95000, '2022-01-15'),
        (2, 'Bob Smith', 'bob@company.com', 35, 'Marketing', 75000, '2021-03-20'),
        (3, 'Carol Davis', 'carol@company.com', 42, 'Engineering', 110000, '2020-06-10'),
        (4, 'David Wilson', 'david@company.com', 31, 'Sales', 85000, '2022-08-05'),
        (5, 'Eve Brown', 'eve@company.com', 29, 'Engineering', 98000, '2023-02-12'),
        (6, 'Frank Miller', 'frank@company.com', 38, 'Marketing', 82000, '2021-11-30'),
        (7, 'Grace Lee', 'grace@company.com', 33, 'Engineering', 105000, '2022-04-18'),
        (8, 'Henry Taylor', 'henry@company.com', 45, 'Sales', 92000, '2020-09-25')
    ]
    
    cursor.executemany(
        "INSERT INTO users (id, name, email, age, department, salary, hire_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
        users_data
    )
    
    # Insert sample projects
    projects_data = [
        (1, 'Web Platform Redesign', 'Engineering', 500000, 'Active'),
        (2, 'Marketing Campaign Q4', 'Marketing', 150000, 'Planning'),
        (3, 'Sales Automation Tool', 'Sales', 300000, 'Active'),
        (4, 'Mobile App Development', 'Engineering', 750000, 'Active'),
        (5, 'Customer Analytics', 'Marketing', 200000, 'Completed')
    ]
    
    cursor.executemany(
        "INSERT INTO projects (id, name, department, budget, status) VALUES (?, ?, ?, ?, ?)",
        projects_data
    )
    
    # Insert user-project assignments
    assignments_data = [
        (1, 1, 'Lead Developer'), (3, 1, 'Senior Developer'), (5, 1, 'Developer'),
        (7, 4, 'Lead Developer'), (1, 4, 'Developer'),
        (2, 2, 'Campaign Manager'), (6, 2, 'Marketing Specialist'),
        (4, 3, 'Sales Lead'), (8, 3, 'Sales Representative'),
        (2, 5, 'Data Analyst'), (6, 5, 'Marketing Analyst')
    ]
    
    cursor.executemany(
        "INSERT INTO user_projects (user_id, project_id, role) VALUES (?, ?, ?)",
        assignments_data
    )
    
    conn.commit()
    conn.close()
    
    return db_path


def create_sample_queries():
    """Create sample optimized queries for demonstration."""
    return [
        OptimizedQuery(
            query_id="engineering_team_size",
            sql="SELECT COUNT(*) as count FROM users WHERE department = 'Engineering'",
            field_name="engineering_team_size",
            execution_priority=1,
            estimated_rows=1,
            estimated_time=0.05,
            complexity=QueryComplexity.SIMPLE,
            tables_used=["users"]
        ),
        OptimizedQuery(
            query_id="average_salary_by_dept",
            sql="""
                SELECT department, AVG(salary) as avg_salary, COUNT(*) as employee_count
                FROM users 
                GROUP BY department 
                ORDER BY avg_salary DESC
            """,
            field_name="department_salary_stats",
            execution_priority=2,
            estimated_rows=3,
            estimated_time=0.1,
            complexity=QueryComplexity.MODERATE,
            tables_used=["users"]
        ),
        OptimizedQuery(
            query_id="active_projects_budget",
            sql="SELECT SUM(budget) as total_budget FROM projects WHERE status = 'Active'",
            field_name="active_projects_total_budget",
            execution_priority=3,
            estimated_rows=1,
            estimated_time=0.05,
            complexity=QueryComplexity.SIMPLE,
            tables_used=["projects"]
        ),
        OptimizedQuery(
            query_id="project_team_composition",
            sql="""
                SELECT 
                    p.name as project_name,
                    COUNT(up.user_id) as team_size,
                    GROUP_CONCAT(u.name) as team_members
                FROM projects p
                LEFT JOIN user_projects up ON p.id = up.project_id
                LEFT JOIN users u ON up.user_id = u.id
                WHERE p.status = 'Active'
                GROUP BY p.id, p.name
            """,
            field_name="active_project_teams",
            execution_priority=4,
            estimated_rows=3,
            estimated_time=0.2,
            complexity=QueryComplexity.COMPLEX,
            tables_used=["projects", "user_projects", "users"]
        ),
        OptimizedQuery(
            query_id="senior_employees",
            sql="""
                SELECT name, department, age, salary, hire_date
                FROM users 
                WHERE age >= 35 AND salary >= 90000
                ORDER BY salary DESC
            """,
            field_name="senior_high_earners",
            execution_priority=5,
            estimated_rows=4,
            estimated_time=0.08,
            complexity=QueryComplexity.MODERATE,
            tables_used=["users"]
        )
    ]


async def demonstrate_parallel_extraction():
    """Demonstrate parallel data extraction capabilities."""
    print("🚀 Lightning Data Extractor - Parallel Processing Demo")
    print("=" * 60)
    
    # Create sample database
    print("📊 Creating sample database...")
    db_path = await create_sample_database()
    
    try:
        # Configure the parallel data extractor
        print("⚙️  Configuring parallel data extractor...")
        
        connection_config = ConnectionConfig(
            connection_type="sqlite",
            connection_string=f"sqlite://{db_path}",
            pool_size=5,
            min_connections=2,
            max_idle_time=300,
            connection_timeout=30
        )
        
        cache_config = CacheConfig(
            redis_url="redis://localhost:6379/15",  # Test database
            default_ttl=300,  # 5 minutes
            max_ttl=3600      # 1 hour
        )
        
        stream_config = StreamConfig(
            max_concurrent_streams=10,
            stream_timeout=60,
            buffer_size=50
        )
        
        extractor_config = ExtractorConfig(
            max_concurrent_queries=5,
            query_timeout=30,
            retry_attempts=2,
            enable_performance_monitoring=True,
            connection_config=connection_config,
            cache_config=cache_config,
            stream_config=stream_config
        )
        
        # Create extraction context
        extraction_context = ExtractionContext(
            request_id="demo_request_001",
            intent=ExtractionIntent.PERSONA,
            sector=TargetSector.TECHNOLOGY,
            output_schema={
                "engineering_team_size": "integer",
                "department_salary_stats": "array",
                "active_projects_total_budget": "number",
                "active_project_teams": "array",
                "senior_high_earners": "array"
            },
            performance_requirements=PerformanceRequirements(
                max_processing_time=30,
                streaming_enabled=True,
                cache_enabled=True,
                parallel_processing=True
            )
        )
        
        # Initialize the parallel data extractor
        print("🔧 Initializing parallel data extractor...")
        extractor = ParallelDataExtractor(extractor_config)
        
        # Create sample queries
        queries = create_sample_queries()
        print(f"📝 Created {len(queries)} sample queries")
        
        # Display connection pool stats
        print("\n📊 Connection Pool Statistics:")
        pool_stats = await extractor.get_connection_stats()
        for key, value in pool_stats.items():
            print(f"   {key}: {value}")
        
        # Execute queries in parallel with streaming results
        print("\n⚡ Executing queries in parallel...")
        print("-" * 40)
        
        start_time = datetime.now()
        results = []
        
        async for result in extractor.execute_queries(queries, extraction_context):
            execution_time = result.execution_time or 0
            status = "✅ SUCCESS" if result.error is None else "❌ FAILED"
            
            print(f"{status} {result.field_name}")
            print(f"   ⏱️  Execution time: {execution_time:.3f}s")
            print(f"   🎯 Confidence: {result.confidence:.2f}")
            print(f"   📊 Data preview: {str(result.data)[:100]}{'...' if len(str(result.data)) > 100 else ''}")
            
            if result.error:
                print(f"   ❗ Error: {result.error}")
            
            print()
            results.append(result)
        
        total_time = (datetime.now() - start_time).total_seconds()
        print(f"🏁 Total execution time: {total_time:.3f}s")
        print(f"📈 Processed {len(results)} queries")
        
        # Display performance metrics
        print("\n📊 Performance Metrics:")
        metrics = extractor.get_performance_metrics()
        if metrics:
            print(f"   Total queries executed: {metrics.get('total_queries', 0)}")
            print(f"   Cache hits: {metrics.get('cache_hits', 0)}")
            print(f"   Active queries: {metrics.get('active_queries', 0)}")
            
            if metrics.get('latest_snapshot'):
                snapshot = metrics['latest_snapshot']
                print(f"   Queries per second: {snapshot.get('queries_per_second', 0):.2f}")
                print(f"   Cache hit rate: {snapshot.get('cache_hit_rate', 0):.1f}%")
                print(f"   Error rate: {snapshot.get('error_rate', 0):.1f}%")
        
        # Display query execution history
        print("\n📋 Query Execution History:")
        query_history = extractor.get_query_history(limit=10)
        if query_history:
            for i, query_metric in enumerate(query_history[-5:], 1):  # Show last 5
                print(f"   {i}. {query_metric['field_name']} - {query_metric['execution_time']:.3f}s")
        
        # Test caching by running the same queries again
        print("\n🔄 Testing cache performance (re-running queries)...")
        cache_start_time = datetime.now()
        
        cached_results = []
        async for result in extractor.execute_queries(queries[:2], extraction_context):  # Run first 2 queries
            cached_results.append(result)
        
        cache_total_time = (datetime.now() - cache_start_time).total_seconds()
        print(f"⚡ Cached execution time: {cache_total_time:.3f}s")
        print(f"🚀 Speed improvement: {((total_time - cache_total_time) / total_time * 100):.1f}%")
        
        # Display cache statistics
        print("\n💾 Cache Statistics:")
        try:
            cache_stats = await extractor.get_cache_stats()
            if cache_stats:
                print(f"   Active entries: {cache_stats.get('active_entries', 0)}")
                print(f"   Total requests: {cache_stats.get('total_requests', 0)}")
                print(f"   Cache hits: {cache_stats.get('cache_hits', 0)}")
                print(f"   Hit rate: {cache_stats.get('hit_rate', 0):.1f}%")
        except Exception as e:
            print(f"   Cache stats unavailable: {e}")
        
        # Display active alerts (if any)
        alerts = extractor.get_active_alerts()
        if alerts:
            print(f"\n⚠️  Active Performance Alerts ({len(alerts)}):")
            for alert in alerts:
                print(f"   {alert['severity'].upper()}: {alert['message']}")
        else:
            print("\n✅ No active performance alerts")
        
        # Clean up
        await extractor.close()
        print("\n🔒 Extractor closed successfully")
        
    finally:
        # Clean up database file
        if os.path.exists(db_path):
            os.unlink(db_path)
            print("🗑️  Cleaned up temporary database")


async def main():
    """Main demo function."""
    try:
        await demonstrate_parallel_extraction()
    except KeyboardInterrupt:
        print("\n⏹️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("Starting Lightning Data Extractor Demo...")
    asyncio.run(main())