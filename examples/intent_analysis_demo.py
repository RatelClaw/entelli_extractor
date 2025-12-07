"""Demo script for Intent Analysis Agent (Orchestrator).

This script demonstrates how to use the IntentAnalysisAgent to:
1. Analyze user requests and parse intent
2. Create execution plans
3. Orchestrate multi-agent workflows
"""

import asyncio
import logging
from pathlib import Path

from src.multi_agent_extractor.agents.intent_analysis_agent import IntentAnalysisAgent
from src.multi_agent_extractor.models.schemas import RequestSchema
from src.multi_agent_extractor.llm.factory import LLMProviderFactory
from src.multi_agent_extractor.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def demo_intent_analysis():
    """Demonstrate intent analysis and execution planning."""
    
    logger.info("=" * 80)
    logger.info("Intent Analysis Agent Demo")
    logger.info("=" * 80)
    
    # Load configuration
    config = get_config()
    logger.info(f"Using LLM provider: {config.llm_provider}")
    
    # Create LLM provider
    llm_provider = LLMProviderFactory.create_provider()
    
    # Create Intent Analysis Agent
    agent = IntentAnalysisAgent(llm_provider=llm_provider)
    logger.info("Created IntentAnalysisAgent")
    
    # Example 1: Structured data only
    logger.info("\n" + "=" * 80)
    logger.info("Example 1: Structured Data Extraction")
    logger.info("=" * 80)
    
    request1 = RequestSchema(
        request_id="demo-001",
        user_intent="Extract user profile information including name, age, and email",
        structured_input_file_paths_csv=["data/users.csv"],
        structured_input_file_paths_json=["data/users.json"],
        desired_output_schema={
            "name": "string",
            "age": "number",
            "email": "string",
            "location": "string"
        },
        optional_output_schema={
            "phone": "string",
            "company": "string"
        }
    )
    
    try:
        plan1 = await agent.execute(request_id=request1.request_id, request=request1)
        
        logger.info(f"\nExecution Plan Created:")
        logger.info(f"  Request ID: {plan1.request_id}")
        logger.info(f"  Pipelines: {[p.value for p in plan1.pipelines]}")
        logger.info(f"  Number of stages: {len(plan1.stages)}")
        logger.info(f"  Intent objectives: {plan1.intent.get('objectives', [])}")
        
        logger.info("\nStages:")
        for i, stage in enumerate(plan1.stages, 1):
            logger.info(f"  {i}. {stage['stage_id']} ({stage['agent']})")
            logger.info(f"     Description: {stage['description']}")
            deps = plan1.dependencies.get(stage['stage_id'], [])
            if deps:
                logger.info(f"     Dependencies: {deps}")
        
    except Exception as e:
        logger.error(f"Error in Example 1: {e}", exc_info=True)
    
    # Example 2: Unstructured data only
    logger.info("\n" + "=" * 80)
    logger.info("Example 2: Unstructured Data Extraction")
    logger.info("=" * 80)
    
    request2 = RequestSchema(
        request_id="demo-002",
        user_intent="Extract key facts about the company from annual reports",
        unstructured_input_file_paths=["reports/annual_report_2023.pdf"],
        additional_markdown_instructions="""
        Focus on:
        - Financial metrics (revenue, profit, growth)
        - Key executives and leadership
        - Strategic initiatives
        """,
        desired_output_schema={
            "company_name": "string",
            "revenue": "number",
            "profit": "number",
            "ceo": "string",
            "key_initiatives": "list"
        }
    )
    
    try:
        plan2 = await agent.execute(request_id=request2.request_id, request=request2)
        
        logger.info(f"\nExecution Plan Created:")
        logger.info(f"  Request ID: {plan2.request_id}")
        logger.info(f"  Pipelines: {[p.value for p in plan2.pipelines]}")
        logger.info(f"  Number of stages: {len(plan2.stages)}")
        logger.info(f"  Complexity: {plan2.intent.get('complexity', 'unknown')}")
        
    except Exception as e:
        logger.error(f"Error in Example 2: {e}", exc_info=True)
    
    # Example 3: Mixed data sources
    logger.info("\n" + "=" * 80)
    logger.info("Example 3: Mixed Data Sources (Structured + Unstructured)")
    logger.info("=" * 80)
    
    request3 = RequestSchema(
        request_id="demo-003",
        user_intent="Create comprehensive customer profiles by combining database records with support tickets",
        structured_input_file_paths_csv=["data/customers.csv"],
        unstructured_input_file_paths=["tickets/support_tickets.pdf"],
        desired_output_schema={
            "customer_id": "string",
            "name": "string",
            "email": "string",
            "total_tickets": "number",
            "satisfaction_score": "number",
            "main_issues": "list"
        },
        previous_output_data={
            "customer_id": "CUST-001",
            "name": "John Doe",
            "email": "john@example.com"
        }
    )
    
    try:
        plan3 = await agent.execute(request_id=request3.request_id, request=request3)
        
        logger.info(f"\nExecution Plan Created:")
        logger.info(f"  Request ID: {plan3.request_id}")
        logger.info(f"  Pipelines: {[p.value for p in plan3.pipelines]}")
        logger.info(f"  Number of stages: {len(plan3.stages)}")
        logger.info(f"  Has previous output: Yes")
        
        # Demonstrate orchestration (with placeholder agents)
        logger.info("\n" + "-" * 80)
        logger.info("Demonstrating Orchestration")
        logger.info("-" * 80)
        
        orchestration_result = await agent.orchestrate(plan3)
        
        logger.info(f"\nOrchestration Result:")
        logger.info(f"  Success: {orchestration_result['success']}")
        logger.info(f"  Completed stages: {len(orchestration_result['completed_stages'])}")
        logger.info(f"  Failed stages: {len(orchestration_result['failed_stages'])}")
        
        if orchestration_result['completed_stages']:
            logger.info(f"\n  Completed: {orchestration_result['completed_stages']}")
        
        if orchestration_result['failed_stages']:
            logger.info(f"  Failed: {orchestration_result['failed_stages']}")
        
    except Exception as e:
        logger.error(f"Error in Example 3: {e}", exc_info=True)
    
    logger.info("\n" + "=" * 80)
    logger.info("Demo Complete")
    logger.info("=" * 80)


async def demo_tools():
    """Demonstrate individual tools."""
    
    logger.info("\n" + "=" * 80)
    logger.info("Tools Demo")
    logger.info("=" * 80)
    
    # Create LLM provider
    llm_provider = LLMProviderFactory.create_provider()
    
    # Import tools
    from src.multi_agent_extractor.agents.intent_analysis_agent import (
        IntentParserTool,
        SchemaAnalyzerTool,
        ExecutionPlannerTool
    )
    from src.multi_agent_extractor.models.agent_models import PipelineType
    
    # Demo Intent Parser
    logger.info("\n1. Intent Parser Tool")
    logger.info("-" * 40)
    
    intent_parser = IntentParserTool(llm_provider)
    intent_result = await intent_parser.parse_intent(
        user_intent="Extract customer information from sales data",
        output_schema={"customer_name": "string", "total_sales": "number"}
    )
    
    logger.info(f"Objectives: {intent_result.get('objectives', [])}")
    logger.info(f"Data types: {intent_result.get('required_data_types', [])}")
    logger.info(f"Complexity: {intent_result.get('complexity', 'unknown')}")
    
    # Demo Schema Analyzer
    logger.info("\n2. Schema Analyzer Tool")
    logger.info("-" * 40)
    
    schema_analyzer = SchemaAnalyzerTool(llm_provider)
    schema_result = await schema_analyzer.analyze_schema(
        desired_schema={"name": "string", "age": "number"},
        optional_schema={"email": "string"}
    )
    
    logger.info(f"Fields analyzed: {len(schema_result.get('fields', {}))}")
    logger.info(f"Relationships: {schema_result.get('relationships', [])}")
    
    # Demo Execution Planner
    logger.info("\n3. Execution Planner Tool")
    logger.info("-" * 40)
    
    execution_planner = ExecutionPlannerTool(llm_provider)
    plan = execution_planner.create_execution_plan(
        request_id="tool-demo",
        intent_analysis=intent_result,
        schema_analysis=schema_result,
        pipelines=[PipelineType.STRUCTURED, PipelineType.UNSTRUCTURED],
        has_previous_output=False
    )
    
    logger.info(f"Plan created with {len(plan.stages)} stages")
    logger.info(f"Pipelines: {[p.value for p in plan.pipelines]}")


async def main():
    """Run all demos."""
    try:
        await demo_intent_analysis()
        await demo_tools()
    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
