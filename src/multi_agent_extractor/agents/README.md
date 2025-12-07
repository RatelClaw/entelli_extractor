# Agents Module

This module contains the agent implementations for the Multi-Agent Data Extractor system.

## Intent Analysis Agent (Orchestrator)

The Intent Analysis Agent is the central orchestrator that coordinates all other agents in the system.

### Responsibilities

1. **Intent Parsing**: Analyzes user intent and output schema to understand extraction requirements
2. **Pipeline Determination**: Decides which pipelines (structured/unstructured) to activate
3. **Execution Planning**: Creates a dependency graph (DAG) of agent tasks
4. **Orchestration**: Coordinates agent execution with dependency resolution
5. **Error Handling**: Manages failures and triggers retries through the error handler

### Architecture

```
IntentAnalysisAgent
├── IntentParserTool          # Parses user intent using LLM
├── SchemaAnalyzerTool        # Analyzes output schema requirements
└── ExecutionPlannerTool      # Creates execution plans with dependencies
```

### Usage

```python
from src.multi_agent_extractor.agents import IntentAnalysisAgent
from src.multi_agent_extractor.llm.factory import LLMProviderFactory
from src.multi_agent_extractor.models.schemas import RequestSchema

# Create LLM provider
llm_provider = LLMProviderFactory.create_provider()

# Create agent
agent = IntentAnalysisAgent(llm_provider=llm_provider)

# Create request
request = RequestSchema(
    request_id="req-001",
    user_intent="Extract user profiles",
    structured_input_file_paths_csv=["users.csv"],
    desired_output_schema={"name": "string", "age": "number"}
)

# Analyze request and create execution plan
execution_plan = await agent.execute(request_id=request.request_id, request=request)

# Orchestrate agent execution
result = await agent.orchestrate(execution_plan)
```

### Execution Plan Structure

The execution plan contains:

- **request_id**: Unique identifier for the request
- **intent**: Parsed intent analysis with objectives and data requirements
- **pipelines**: List of pipelines to execute (STRUCTURED, UNSTRUCTURED, or both)
- **stages**: Ordered list of execution stages with agent assignments
- **dependencies**: Dependency graph mapping stage IDs to their dependencies

### Stages

The orchestrator creates stages based on active pipelines:

1. **Schema Proposal** (if structured pipeline active)
   - Agent: SchemaProposalAgent
   - Analyzes structured data and proposes unified schema

2. **Document Analysis** (if unstructured pipeline active)
   - Agent: UnstructuredAnalysisAgent
   - Analyzes documents and determines extraction strategy

3. **Structured Extraction** (if structured pipeline active)
   - Agent: StructuredDataExtractionAgent
   - Extracts data from CSV/JSON files

4. **Unstructured Extraction** (if unstructured pipeline active)
   - Agent: EntityFactsExtractionAgent
   - Extracts entities and facts from documents

5. **Output Synthesis** (always)
   - Agent: OutputSynthesisQAAgent
   - Merges outputs, validates quality, handles feedback

### Tools

#### IntentParserTool

Parses user intent using LLM to extract structured information:

```python
from src.multi_agent_extractor.agents.intent_analysis_agent import IntentParserTool

tool = IntentParserTool(llm_provider)
result = await tool.parse_intent(
    user_intent="Extract customer data",
    output_schema={"name": "string", "email": "string"}
)

# Result contains:
# - objectives: List of key goals
# - required_data_types: List of data types needed
# - relationships: Field relationships
# - extraction_hints: Suggestions for data sources
# - complexity: simple|moderate|complex
```

#### SchemaAnalyzerTool

Analyzes output schema to identify data requirements:

```python
from src.multi_agent_extractor.agents.intent_analysis_agent import SchemaAnalyzerTool

tool = SchemaAnalyzerTool(llm_provider)
result = await tool.analyze_schema(
    desired_schema={"name": "string"},
    optional_schema={"age": "number"}
)

# Result contains:
# - fields: Field-level analysis (type, source, complexity)
# - relationships: Field relationships
# - extraction_order: Suggested extraction order
```

#### ExecutionPlannerTool

Creates execution plans from intent and schema analysis:

```python
from src.multi_agent_extractor.agents.intent_analysis_agent import ExecutionPlannerTool
from src.multi_agent_extractor.models.agent_models import PipelineType

tool = ExecutionPlannerTool(llm_provider)
plan = tool.create_execution_plan(
    request_id="req-001",
    intent_analysis=intent_result,
    schema_analysis=schema_result,
    pipelines=[PipelineType.STRUCTURED],
    has_previous_output=False
)
```

### Orchestration

The orchestrator executes stages based on dependency resolution:

1. Identifies stages with all dependencies met
2. Executes ready stages (can be parallelized)
3. Handles failures with retry logic
4. Continues until all stages complete or fail

```python
# Orchestrate execution
result = await agent.orchestrate(execution_plan)

# Result contains:
# - request_id: Request identifier
# - stage_results: Results from each stage
# - completed_stages: List of completed stage IDs
# - failed_stages: List of failed stage IDs
# - success: Boolean indicating overall success
```

### Error Handling

The agent integrates with the ErrorHandler for:

- **Retry Logic**: Exponential backoff for transient failures
- **Circuit Breakers**: Prevent cascading failures across agents
- **Error Classification**: Distinguish transient vs permanent errors

### Observability

The agent extends ObservableAgent for automatic:

- **Structured Logging**: With request_id and agent_name
- **Distributed Tracing**: OpenTelemetry spans for all operations
- **Metrics**: Execution time, success/failure rates

### Requirements Mapping

- **2.1**: Parse user_intent and desired_output_schema
- **2.2**: Identify relevant data sources
- **2.3**: Create execution plan with dependencies
- **2.4**: Manage workflow orchestration
- **10.1**: Handle agent failures with retries
- **14.2**: Agent communication via message passing

### Future Enhancements

1. **Parallel Stage Execution**: Execute independent stages concurrently
2. **Agent Registry**: Dynamic agent lookup and instantiation
3. **Redis Integration**: Message queue for agent communication
4. **Feedback Loop**: Re-trigger extraction based on QA results
5. **State Persistence**: Save and resume execution plans

## Examples

See `examples/intent_analysis_demo.py` for comprehensive usage examples.

## Tests

See `tests/test_intent_analysis_agent.py` for unit tests.
