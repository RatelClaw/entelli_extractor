"""
Demo script showing the Dynamic Query Generator functionality.

This script demonstrates how to use the query generation and optimization
components to create SQL queries for data extraction.
"""

import asyncio
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our components
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from lightning_extractor.query.generator import DynamicQueryGenerator
from lightning_extractor.query.optimizer import QueryOptimizer
from lightning_extractor.query.analyzer import JoinAnalyzer
from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, PerformanceRequirements
)
from lightning_extractor.schema.models import (
    SchemaAnalysis, ScoredColumn, TableAnalysis, TableSchema, ColumnInfo, 
    DataType, UnifiedSchema, ExtractionStrategy
)


def create_sample_schema_analysis() -> SchemaAnalysis:
    """Create a sample schema analysis for demonstration."""
    
    # Create sample columns for users table
    user_columns = [
        ColumnInfo(
            name="user_id",
            data_type=DataType.INTEGER,
            nullable=False,
            unique_values=1000,
            sample_values=[1, 2, 3, 4, 5],
            total_count=1000
        ),
        ColumnInfo(
            name="name",
            data_type=DataType.STRING,
            nullable=False,
            unique_values=950,
            sample_values=["John Doe", "Jane Smith", "Bob Johnson"],
            total_count=1000
        ),
        ColumnInfo(
            name="age",
            data_type=DataType.INTEGER,
            nullable=True,
            unique_values=50,
            sample_values=[25, 30, 35, 42, 28],
            total_count=1000,
            null_count=10
        ),
        ColumnInfo(
            name="email",
            data_type=DataType.STRING,
            nullable=False,
            unique_values=1000,
            sample_values=["john@example.com", "jane@example.com"],
            total_count=1000
        )
    ]
    
    # Create sample columns for accounts table
    account_columns = [
        ColumnInfo(
            name="account_id",
            data_type=DataType.INTEGER,
            nullable=False,
            unique_values=500,
            sample_values=[101, 102, 103, 104, 105],
            total_count=500
        ),
        ColumnInfo(
            name="user_id",
            data_type=DataType.INTEGER,
            nullable=False,
            unique_values=400,
            sample_values=[1, 2, 3, 4, 5],
            total_count=500
        ),
        ColumnInfo(
            name="balance",
            data_type=DataType.FLOAT,
            nullable=False,
            unique_values=450,
            sample_values=[1000.50, 2500.75, 500.00],
            total_count=500
        ),
        ColumnInfo(
            name="account_type",
            data_type=DataType.STRING,
            nullable=False,
            unique_values=3,
            sample_values=["checking", "savings", "investment"],
            total_count=500
        )
    ]
    
    # Create table schemas
    users_table = TableSchema(
        name="users",
        source_id="main_db",
        columns=user_columns,
        row_count=1000,
        sample_data={
            "user_id": [1, 2, 3],
            "name": ["John Doe", "Jane Smith", "Bob Johnson"],
            "age": [25, 30, 35],
            "email": ["john@example.com", "jane@example.com", "bob@example.com"]
        }
    )
    
    accounts_table = TableSchema(
        name="accounts",
        source_id="main_db",
        columns=account_columns,
        row_count=500,
        sample_data={
            "account_id": [101, 102, 103],
            "user_id": [1, 2, 3],
            "balance": [1000.50, 2500.75, 500.00],
            "account_type": ["checking", "savings", "checking"]
        }
    )
    
    # Create table analyses
    users_analysis = TableAnalysis(
        table_schema=users_table,
        relevant_columns=[],
        quality_score=0.9,
        completeness=0.95,
        consistency=0.9,
        extraction_potential=0.85
    )
    
    accounts_analysis = TableAnalysis(
        table_schema=accounts_table,
        relevant_columns=[],
        quality_score=0.85,
        completeness=0.9,
        consistency=0.85,
        extraction_potential=0.8
    )
    
    # Create scored columns
    scored_columns = [
        ScoredColumn(
            table_name="users",
            column_info=user_columns[1],  # name
            relevance_score=0.95,
            intent_alignment=0.9,
            sector_relevance=0.8,
            output_mapping="customer_name",
            confidence=0.9,
            reasoning="Name column directly maps to customer name output"
        ),
        ScoredColumn(
            table_name="users",
            column_info=user_columns[2],  # age
            relevance_score=0.8,
            intent_alignment=0.85,
            sector_relevance=0.7,
            output_mapping="customer_age",
            confidence=0.8,
            reasoning="Age column provides demographic information"
        ),
        ScoredColumn(
            table_name="accounts",
            column_info=account_columns[2],  # balance
            relevance_score=0.9,
            intent_alignment=0.95,
            sector_relevance=0.95,
            output_mapping="account_balance",
            confidence=0.9,
            reasoning="Balance is key financial metric"
        ),
        ScoredColumn(
            table_name="accounts",
            column_info=account_columns[3],  # account_type
            relevance_score=0.7,
            intent_alignment=0.8,
            sector_relevance=0.85,
            output_mapping="account_type",
            confidence=0.75,
            reasoning="Account type provides context for financial analysis"
        )
    ]
    
    # Create unified schema
    unified_schema = UnifiedSchema(
        output_fields={
            "customer_name": user_columns[1],
            "customer_age": user_columns[2],
            "account_balance": account_columns[2],
            "account_type": account_columns[3]
        },
        source_mappings={
            "customer_name": ["users.name"],
            "customer_age": ["users.age"],
            "account_balance": ["accounts.balance"],
            "account_type": ["accounts.account_type"]
        },
        resolved_conflicts=[],
        unresolved_conflicts=[],
        confidence=0.85
    )
    
    # Create extraction strategy
    extraction_strategy = ExtractionStrategy(
        priority_fields=["customer_name", "account_balance"],
        optional_fields=["customer_age", "account_type"],
        join_requirements={"accounts": ["users"]},
        filtering_conditions={"accounts.balance": "> 0"},
        aggregation_rules={},
        transformation_rules={},
        estimated_complexity=0.6,
        estimated_time=2.5
    )
    
    return SchemaAnalysis(
        request_id="demo-123",
        tables=[users_analysis, accounts_analysis],
        scored_columns=scored_columns,
        unified_schema=unified_schema,
        extraction_strategy=extraction_strategy,
        overall_confidence=0.85
    )


def create_sample_extraction_context() -> ExtractionContext:
    """Create a sample extraction context for demonstration."""
    return ExtractionContext(
        request_id="demo-123",
        intent=ExtractionIntent.FINANCIAL_ANALYSIS,
        sector=TargetSector.FINANCE,
        instructions="Extract customer financial profile including demographics and account information",
        output_schema={
            "customer_name": {"type": "string", "required": True},
            "customer_age": {"type": "integer", "required": False},
            "account_balance": {"type": "float", "required": True},
            "account_type": {"type": "string", "required": False}
        },
        optional_schema={
            "email": {"type": "string", "required": False}
        },
        performance_requirements=PerformanceRequirements(
            max_processing_time=10,
            streaming_enabled=True,
            cache_enabled=True,
            parallel_processing=True
        )
    )


async def demonstrate_query_generation():
    """Demonstrate the query generation process."""
    
    print("🚀 Lightning Data Extractor - Query Generator Demo")
    print("=" * 60)
    
    # Create components
    print("\n1. Initializing components...")
    join_analyzer = JoinAnalyzer()
    query_optimizer = QueryOptimizer()
    query_generator = DynamicQueryGenerator(query_optimizer, join_analyzer)
    
    # Create sample data
    print("\n2. Creating sample schema analysis and extraction context...")
    schema_analysis = create_sample_schema_analysis()
    extraction_context = create_sample_extraction_context()
    
    print(f"   - Tables analyzed: {len(schema_analysis.tables)}")
    print(f"   - Scored columns: {len(schema_analysis.scored_columns)}")
    print(f"   - Output fields: {len(extraction_context.output_schema)}")
    
    # Generate queries
    print("\n3. Generating optimized queries...")
    start_time = datetime.now()
    
    queries = await query_generator.generate_queries(
        schema_analysis, extraction_context
    )
    
    generation_time = (datetime.now() - start_time).total_seconds()
    
    print(f"   ✅ Generated {len(queries)} queries in {generation_time:.3f} seconds")
    
    # Display query details
    print("\n4. Generated Query Details:")
    print("-" * 40)
    
    for i, query in enumerate(queries, 1):
        print(f"\n   Query {i}: {query.field_name}")
        print(f"   Priority: {query.execution_priority}")
        print(f"   Complexity: {query.complexity.value}")
        print(f"   Estimated Time: {query.estimated_time:.3f}s")
        print(f"   Tables Used: {', '.join(query.tables_used)}")
        print(f"   SQL:")
        # Format SQL for better readability
        sql_lines = query.sql.split('\n')
        for line in sql_lines:
            print(f"     {line}")
        
        if query.optimization_notes:
            print(f"   Optimization Notes:")
            for note in query.optimization_notes:
                print(f"     • {note}")
    
    # Create execution plan
    print("\n5. Creating execution plan...")
    execution_plan = await query_optimizer.create_execution_plan(
        queries, extraction_context
    )
    
    print(f"   ✅ Execution plan created")
    print(f"   - Total estimated time: {execution_plan.total_estimated_time:.3f}s")
    print(f"   - Parallel groups: {len(execution_plan.parallel_groups)}")
    print(f"   - Optimization strategy: {execution_plan.optimization_strategy}")
    
    # Display execution order
    print(f"\n   Execution Order:")
    for i, query_id in enumerate(execution_plan.execution_order, 1):
        query = next(q for q in queries if q.query_id == query_id)
        print(f"     {i}. {query.field_name} (Priority: {query.execution_priority})")
    
    # Display parallel groups
    print(f"\n   Parallel Execution Groups:")
    for i, group in enumerate(execution_plan.parallel_groups, 1):
        group_queries = [next(q for q in queries if q.query_id == qid) for qid in group]
        group_names = [q.field_name for q in group_queries]
        print(f"     Group {i}: {', '.join(group_names)}")
    
    # Display resource requirements
    print(f"\n   Resource Requirements:")
    for key, value in execution_plan.resource_requirements.items():
        print(f"     • {key}: {value}")
    
    print("\n6. Demo completed successfully! 🎉")
    print("\nThe query generator has successfully:")
    print("   ✅ Analyzed schema relationships")
    print("   ✅ Generated optimized SQL queries")
    print("   ✅ Determined execution priorities")
    print("   ✅ Created parallel execution groups")
    print("   ✅ Applied domain-specific optimizations")


async def demonstrate_join_analysis():
    """Demonstrate join analysis capabilities."""
    
    print("\n" + "=" * 60)
    print("🔗 Join Analysis Demo")
    print("=" * 60)
    
    # Create join analyzer
    join_analyzer = JoinAnalyzer()
    schema_analysis = create_sample_schema_analysis()
    
    # Get columns from multiple tables
    multi_table_columns = [
        col for col in schema_analysis.scored_columns 
        if col.table_name in ["users", "accounts"]
    ]
    
    print(f"\n1. Analyzing joins for {len(multi_table_columns)} columns across multiple tables...")
    
    # Analyze joins
    join_strategy = await join_analyzer.analyze_joins(
        multi_table_columns, schema_analysis
    )
    
    print(f"   ✅ Join analysis completed")
    print(f"   - Tables involved: {', '.join(join_strategy.tables)}")
    print(f"   - Join conditions: {len(join_strategy.join_conditions)}")
    print(f"   - Complexity score: {join_strategy.complexity_score:.3f}")
    print(f"   - Estimated result rows: {join_strategy.estimated_rows}")
    
    # Display join conditions
    if join_strategy.join_conditions:
        print(f"\n   Join Conditions:")
        for i, condition in enumerate(join_strategy.join_conditions, 1):
            print(f"     {i}. {condition.left_table}.{condition.left_column}")
            print(f"        {condition.join_type.value} JOIN {condition.right_table}")
            print(f"        ON {condition.left_table}.{condition.left_column} {condition.condition_operator} {condition.right_table}.{condition.right_column}")
    
    # Display join order
    print(f"\n   Optimal Join Order:")
    for i, table in enumerate(join_strategy.join_order, 1):
        print(f"     {i}. {table}")


if __name__ == "__main__":
    print("Starting Lightning Data Extractor Query Generator Demo...")
    
    try:
        # Run the main demo
        asyncio.run(demonstrate_query_generation())
        
        # Run join analysis demo
        asyncio.run(demonstrate_join_analysis())
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        raise