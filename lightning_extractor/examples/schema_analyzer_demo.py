#!/usr/bin/env python3
"""
Schema Analyzer Demo

This script demonstrates the intelligent schema analyzer functionality
for dynamic table analysis and conflict resolution.
"""

import asyncio
import logging
from unittest.mock import AsyncMock

from lightning_extractor.core.models import (
    ExtractionContext,
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements,
)
from lightning_extractor.schema.models import (
    TableSchema,
    ColumnInfo,
    DataType,
)
from lightning_extractor.schema.analyzer import IntelligentSchemaAnalyzer

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Run the schema analyzer demo."""
    logger.info("Starting Schema Analyzer Demo")
    
    # Create mock LLM provider
    mock_llm_provider = AsyncMock()
    mock_llm_provider.generate.return_value = "0.8"
    
    # Create extraction context
    context = ExtractionContext(
        request_id="demo-123",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.FINANCE,
        instructions="Extract user demographic and financial information",
        output_schema={
            "name": {"type": "string", "required": True},
            "age": {"type": "integer", "required": True},
            "balance": {"type": "float", "required": True},
            "email": {"type": "string", "required": False},
        },
        optional_schema={
            "phone": {"type": "string"},
            "address": {"type": "string"},
        },
        performance_requirements=PerformanceRequirements(),
    )
    
    # Create sample table schemas with potential conflicts
    table1 = TableSchema(
        name="users",
        source_id="database1",
        columns=[
            ColumnInfo(
                name="user_name",
                data_type=DataType.STRING,
                nullable=False,
                unique_values=1000,
                sample_values=["John Doe", "Jane Smith", "Bob Johnson"],
                total_count=1000,
                null_count=0,
            ),
            ColumnInfo(
                name="age",
                data_type=DataType.INTEGER,
                nullable=True,
                unique_values=50,
                sample_values=[25, 30, 35, 40, 45],
                min_value=18,
                max_value=65,
                total_count=1000,
                null_count=10,
            ),
            ColumnInfo(
                name="account_balance",
                data_type=DataType.FLOAT,
                nullable=True,
                unique_values=950,
                sample_values=[1000.50, 2500.75, 500.00, 10000.25],
                min_value=0.0,
                max_value=50000.0,
                total_count=1000,
                null_count=5,
            ),
        ],
        row_count=1000,
        sample_data={
            "user_name": ["John Doe", "Jane Smith", "Bob Johnson"],
            "age": [25, 30, 35],
            "account_balance": [1000.50, 2500.75, 500.00],
        },
    )
    
    table2 = TableSchema(
        name="profiles",
        source_id="database2",
        columns=[
            ColumnInfo(
                name="full_name",
                data_type=DataType.STRING,
                nullable=True,
                unique_values=980,
                sample_values=["John A. Doe", "Jane B. Smith", "Robert Johnson"],
                total_count=1000,
                null_count=20,
            ),
            ColumnInfo(
                name="user_age",
                data_type=DataType.STRING,  # Potential type conflict
                nullable=False,
                unique_values=45,
                sample_values=["25", "30", "35", "40"],
                total_count=1000,
                null_count=0,
            ),
            ColumnInfo(
                name="email_address",
                data_type=DataType.STRING,
                nullable=True,
                unique_values=950,
                sample_values=["john@example.com", "jane@example.com"],
                total_count=1000,
                null_count=50,
            ),
        ],
        row_count=1000,
        sample_data={
            "full_name": ["John A. Doe", "Jane B. Smith"],
            "user_age": ["25", "30"],
            "email_address": ["john@example.com", "jane@example.com"],
        },
    )
    
    # Initialize schema analyzer
    analyzer = IntelligentSchemaAnalyzer(mock_llm_provider)
    
    # Analyze schemas
    logger.info("Analyzing schemas...")
    analysis = await analyzer.analyze_schemas([table1, table2], context)
    
    # Display results
    logger.info("=== Schema Analysis Results ===")
    logger.info(f"Request ID: {analysis.request_id}")
    logger.info(f"Overall Confidence: {analysis.overall_confidence:.2f}")
    logger.info(f"Number of Tables: {len(analysis.tables)}")
    logger.info(f"Number of Scored Columns: {len(analysis.scored_columns)}")
    
    logger.info("\n=== Table Analysis ===")
    for table_analysis in analysis.tables:
        table = table_analysis.table_schema
        logger.info(f"\nTable: {table.name}")
        logger.info(f"  Quality Score: {table_analysis.quality_score:.2f}")
        logger.info(f"  Completeness: {table_analysis.completeness:.2f}")
        logger.info(f"  Consistency: {table_analysis.consistency:.2f}")
        logger.info(f"  Extraction Potential: {table_analysis.extraction_potential:.2f}")
        
        logger.info("  Top Columns:")
        for col in sorted(table_analysis.relevant_columns, key=lambda x: x.relevance_score, reverse=True)[:3]:
            logger.info(f"    - {col.column_info.name}: {col.relevance_score:.2f} (maps to: {col.output_mapping})")
    
    logger.info("\n=== Unified Schema ===")
    unified = analysis.unified_schema
    logger.info(f"Confidence: {unified.confidence:.2f}")
    logger.info(f"Output Fields: {list(unified.output_fields.keys())}")
    logger.info(f"Resolved Conflicts: {len(unified.resolved_conflicts)}")
    logger.info(f"Unresolved Conflicts: {len(unified.unresolved_conflicts)}")
    
    if unified.resolved_conflicts:
        logger.info("\nResolved Conflicts:")
        for resolution in unified.resolved_conflicts:
            logger.info(f"  - {resolution.conflict.conflict_type.value}: {resolution.resolution_strategy}")
    
    if unified.unresolved_conflicts:
        logger.info("\nUnresolved Conflicts:")
        for conflict in unified.unresolved_conflicts:
            logger.info(f"  - {conflict.conflict_type.value}: {conflict.description}")
    
    logger.info("\n=== Extraction Strategy ===")
    strategy = analysis.extraction_strategy
    logger.info(f"Priority Fields: {strategy.priority_fields}")
    logger.info(f"Optional Fields: {strategy.optional_fields}")
    logger.info(f"Estimated Complexity: {strategy.estimated_complexity:.2f}")
    logger.info(f"Estimated Time: {strategy.estimated_time:.1f} seconds")
    
    if strategy.join_requirements:
        logger.info(f"Join Requirements: {strategy.join_requirements}")
    
    logger.info("\n=== Quality Metrics ===")
    for metric, value in unified.quality_metrics.items():
        logger.info(f"{metric}: {value:.2f}")
    
    logger.info("\nSchema Analyzer Demo completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())