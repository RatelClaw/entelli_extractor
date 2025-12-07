"""Tests for Intent Analysis Agent (Orchestrator)."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.multi_agent_extractor.agents.intent_analysis_agent import (
    IntentAnalysisAgent,
    IntentParserTool,
    SchemaAnalyzerTool,
    ExecutionPlannerTool,
)
from src.multi_agent_extractor.models.schemas import RequestSchema
from src.multi_agent_extractor.models.agent_models import ExecutionPlan, PipelineType
from src.multi_agent_extractor.llm.provider import LLMProvider
from src.multi_agent_extractor.utils.error_handler import ErrorHandler


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing."""
    
    async def generate(self, prompt: str, temperature: float = 0.7, max_tokens=None, **kwargs):
        """Mock generate method."""
        return '{"fields": {}, "relationships": [], "extraction_order": []}'
    
    async def embed(self, text: str):
        """Mock embed method."""
        return [0.1] * 768
    
    async def analyze_intent(self, user_intent: str, output_schema: dict):
        """Mock analyze_intent method."""
        return {
            "objectives": ["Extract user information"],
            "required_data_types": ["string", "number"],
            "relationships": [],
            "extraction_hints": ["Look in structured data"],
            "complexity": "moderate"
        }
    
    def get_provider_name(self):
        """Mock get_provider_name method."""
        return "mock"


@pytest.fixture
def mock_llm_provider():
    """Create a mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def intent_analysis_agent(mock_llm_provider):
    """Create an IntentAnalysisAgent instance."""
    return IntentAnalysisAgent(llm_provider=mock_llm_provider)


@pytest.fixture
def sample_request():
    """Create a sample request."""
    return RequestSchema(
        request_id="test-123",
        user_intent="Extract user profile information",
        structured_input_file_paths_csv=["users.csv"],
        desired_output_schema={
            "name": "string",
            "age": "number",
            "email": "string"
        }
    )


@pytest.mark.asyncio
async def test_intent_parser_tool(mock_llm_provider):
    """Test IntentParserTool."""
    tool = IntentParserTool(mock_llm_provider)
    
    result = await tool.parse_intent(
        user_intent="Extract user data",
        output_schema={"name": "string"}
    )
    
    assert "objectives" in result
    assert "required_data_types" in result
    assert isinstance(result["objectives"], list)


@pytest.mark.asyncio
async def test_schema_analyzer_tool(mock_llm_provider):
    """Test SchemaAnalyzerTool."""
    tool = SchemaAnalyzerTool(mock_llm_provider)
    
    result = await tool.analyze_schema(
        desired_schema={"name": "string"},
        optional_schema={"age": "number"}
    )
    
    assert "fields" in result
    assert isinstance(result["fields"], dict)


def test_execution_planner_tool(mock_llm_provider):
    """Test ExecutionPlannerTool."""
    tool = ExecutionPlannerTool(mock_llm_provider)
    
    plan = tool.create_execution_plan(
        request_id="test-123",
        intent_analysis={"objectives": ["test"]},
        schema_analysis={"fields": {}},
        pipelines=[PipelineType.STRUCTURED],
        has_previous_output=False
    )
    
    assert isinstance(plan, ExecutionPlan)
    assert plan.request_id == "test-123"
    assert len(plan.stages) > 0
    assert PipelineType.STRUCTURED in plan.pipelines


@pytest.mark.asyncio
async def test_analyze_request(intent_analysis_agent, sample_request):
    """Test analyze_request method."""
    plan = await intent_analysis_agent.analyze_request(sample_request)
    
    assert isinstance(plan, ExecutionPlan)
    assert plan.request_id == sample_request.request_id
    assert len(plan.pipelines) > 0
    assert len(plan.stages) > 0


def test_determine_pipelines_structured(intent_analysis_agent):
    """Test _determine_pipelines with structured data."""
    request = RequestSchema(
        request_id="test-123",
        user_intent="Test",
        structured_input_file_paths_csv=["data.csv"],
        desired_output_schema={"field": "string"}
    )
    
    pipelines = intent_analysis_agent._determine_pipelines(request)
    
    assert PipelineType.STRUCTURED in pipelines
    assert PipelineType.UNSTRUCTURED not in pipelines


def test_determine_pipelines_unstructured(intent_analysis_agent):
    """Test _determine_pipelines with unstructured data."""
    request = RequestSchema(
        request_id="test-123",
        user_intent="Test",
        unstructured_input_file_paths=["doc.pdf"],
        desired_output_schema={"field": "string"}
    )
    
    pipelines = intent_analysis_agent._determine_pipelines(request)
    
    assert PipelineType.UNSTRUCTURED in pipelines
    assert PipelineType.STRUCTURED not in pipelines


def test_determine_pipelines_both(intent_analysis_agent):
    """Test _determine_pipelines with both data types."""
    request = RequestSchema(
        request_id="test-123",
        user_intent="Test",
        structured_input_file_paths_csv=["data.csv"],
        unstructured_input_file_paths=["doc.pdf"],
        desired_output_schema={"field": "string"}
    )
    
    pipelines = intent_analysis_agent._determine_pipelines(request)
    
    assert PipelineType.STRUCTURED in pipelines
    assert PipelineType.UNSTRUCTURED in pipelines


def test_build_dependency_graph(intent_analysis_agent, mock_llm_provider):
    """Test _build_dependency_graph method."""
    planner = ExecutionPlannerTool(mock_llm_provider)
    plan = planner.create_execution_plan(
        request_id="test-123",
        intent_analysis={"objectives": ["test"]},
        schema_analysis={"fields": {}},
        pipelines=[PipelineType.STRUCTURED, PipelineType.UNSTRUCTURED],
        has_previous_output=False
    )
    
    dependency_graph = intent_analysis_agent._build_dependency_graph(plan)
    
    assert isinstance(dependency_graph, dict)
    assert "output_synthesis" in dependency_graph


@pytest.mark.asyncio
async def test_orchestrate_basic(intent_analysis_agent, mock_llm_provider):
    """Test basic orchestration."""
    planner = ExecutionPlannerTool(mock_llm_provider)
    plan = planner.create_execution_plan(
        request_id="test-123",
        intent_analysis={"objectives": ["test"]},
        schema_analysis={"fields": {}},
        pipelines=[PipelineType.STRUCTURED],
        has_previous_output=False
    )
    
    result = await intent_analysis_agent.orchestrate(plan)
    
    assert "request_id" in result
    assert "stage_results" in result
    assert "completed_stages" in result
    assert result["request_id"] == "test-123"


def test_get_ready_stages(intent_analysis_agent):
    """Test _get_ready_stages method."""
    stages = [
        {"stage_id": "stage1"},
        {"stage_id": "stage2"},
        {"stage_id": "stage3"}
    ]
    
    dependency_graph = {
        "stage1": [],
        "stage2": ["stage1"],
        "stage3": ["stage1", "stage2"]
    }
    
    # Initially, only stage1 should be ready
    ready = intent_analysis_agent._get_ready_stages(
        stages, dependency_graph, set(), set()
    )
    assert len(ready) == 1
    assert ready[0]["stage_id"] == "stage1"
    
    # After stage1 completes, stage2 should be ready
    ready = intent_analysis_agent._get_ready_stages(
        stages, dependency_graph, {"stage1"}, set()
    )
    assert len(ready) == 1
    assert ready[0]["stage_id"] == "stage2"
    
    # After stage1 and stage2 complete, stage3 should be ready
    ready = intent_analysis_agent._get_ready_stages(
        stages, dependency_graph, {"stage1", "stage2"}, set()
    )
    assert len(ready) == 1
    assert ready[0]["stage_id"] == "stage3"


def test_prepare_stage_inputs(intent_analysis_agent, mock_llm_provider):
    """Test _prepare_stage_inputs method."""
    planner = ExecutionPlannerTool(mock_llm_provider)
    plan = planner.create_execution_plan(
        request_id="test-123",
        intent_analysis={"objectives": ["test"]},
        schema_analysis={"fields": {}},
        pipelines=[PipelineType.STRUCTURED],
        has_previous_output=False
    )
    
    stage = plan.stages[0]
    stage_results = {}
    
    inputs = intent_analysis_agent._prepare_stage_inputs(
        stage, stage_results, plan
    )
    
    assert "stage_id" in inputs
    assert "intent" in inputs
    assert "request_id" in inputs
    assert inputs["request_id"] == "test-123"
