"""Intent Analysis Agent (Orchestrator) for coordinating multi-agent workflows.

This agent is responsible for:
- Parsing user intent and output schema
- Determining which pipelines to activate
- Creating execution plans with task dependencies
- Orchestrating agent execution
- Managing workflow state

Requirements: 2.1, 2.2, 2.3, 2.4, 10.1, 14.2
"""

import logging
from typing import Dict, List, Any, Optional
import json

from ..models.schemas import RequestSchema
from ..models.agent_models import (
    ExecutionPlan,
    PipelineType,
)
from ..llm.provider import LLMProvider
from ..observability.observable_agent import ObservableAgent
from ..utils.error_handler import ErrorHandler
from ..utils.exceptions import ValidationError, ExtractorError

logger = logging.getLogger(__name__)


class IntentParserTool:
    """Tool for parsing user intent using LLM to extract structured information.
    
    Requirements: 2.1, 2.2
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize the intent parser tool.
        
        Args:
            llm_provider: LLM provider for intent analysis
        """
        self.llm = llm_provider
    
    async def parse_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any],
        additional_instructions: Optional[str] = None
    ) -> Dict[str, Any]:
        """Parse user intent to extract structured objectives and requirements.
        
        Args:
            user_intent: Natural language description of extraction goal
            output_schema: Desired output schema structure
            additional_instructions: Optional markdown instructions
            
        Returns:
            Structured intent analysis with objectives, data types, and hints
        """
        # Use the LLM provider's analyze_intent method
        intent_analysis = await self.llm.analyze_intent(user_intent, output_schema)
        
        # Add additional instructions if provided
        if additional_instructions:
            intent_analysis["additional_instructions"] = additional_instructions
        
        logger.info(
            f"Parsed intent with {len(intent_analysis.get('objectives', []))} objectives"
        )
        
        return intent_analysis


class SchemaAnalyzerTool:
    """Tool for analyzing output schema to identify required data types and relationships.
    
    Requirements: 2.1, 2.2
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize the schema analyzer tool.
        
        Args:
            llm_provider: LLM provider for schema analysis
        """
        self.llm = llm_provider
    
    async def analyze_schema(
        self,
        desired_schema: Dict[str, Any],
        optional_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze output schema to understand data requirements.
        
        Args:
            desired_schema: Required output fields
            optional_schema: Optional output fields
            
        Returns:
            Schema analysis with field types, relationships, and extraction strategies
        """
        prompt = f"""Analyze the following output schema to understand data requirements.

Required Schema:
{json.dumps(desired_schema, indent=2)}

Optional Schema:
{json.dumps(optional_schema, indent=2)}

For each field, identify:
1. Data type (string, number, date, list, object, etc.)
2. Whether it's likely to come from structured or unstructured data
3. Complexity of extraction (simple, moderate, complex)
4. Any relationships or dependencies between fields

Return a JSON object with this structure:
{{
    "fields": {{
        "field_name": {{
            "type": "data_type",
            "source_type": "structured|unstructured|both",
            "complexity": "simple|moderate|complex",
            "required": true|false
        }}
    }},
    "relationships": ["list of field relationships"],
    "extraction_order": ["suggested order of field extraction"]
}}

Respond ONLY with valid JSON, no additional text."""

        try:
            response = await self.llm.generate(prompt, temperature=0.3)
            
            # Clean up response
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            analysis = json.loads(response_text.strip())
            
            logger.info(
                f"Analyzed schema with {len(analysis.get('fields', {}))} fields"
            )
            
            return analysis
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse schema analysis JSON: {e}")
            # Return basic fallback
            all_fields = {**desired_schema, **optional_schema}
            return {
                "fields": {
                    field: {
                        "type": "unknown",
                        "source_type": "both",
                        "complexity": "moderate",
                        "required": field in desired_schema
                    }
                    for field in all_fields.keys()
                },
                "relationships": [],
                "extraction_order": list(all_fields.keys())
            }


class ExecutionPlannerTool:
    """Tool for generating execution plans from intent and available inputs.
    
    Requirements: 2.1, 2.2, 2.3
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize the execution planner tool.
        
        Args:
            llm_provider: LLM provider for planning
        """
        self.llm = llm_provider
    
    def create_execution_plan(
        self,
        request_id: str,
        intent_analysis: Dict[str, Any],
        schema_analysis: Dict[str, Any],
        pipelines: List[PipelineType],
        has_previous_output: bool
    ) -> ExecutionPlan:
        """Create an execution plan with stages and dependencies.
        
        Args:
            request_id: Unique request identifier
            intent_analysis: Parsed intent information
            schema_analysis: Schema analysis results
            pipelines: List of pipelines to execute
            has_previous_output: Whether previous output data exists
            
        Returns:
            ExecutionPlan with stages and dependencies
        """
        stages = []
        dependencies = {}
        
        # Stage 1: Schema Proposal (if structured pipeline is active)
        if PipelineType.STRUCTURED in pipelines:
            stages.append({
                "stage_id": "schema_proposal",
                "agent": "SchemaProposalAgent",
                "description": "Analyze structured data and propose unified schema",
                "inputs": ["structured_files", "intent", "output_schema"],
                "outputs": ["proposed_schema"]
            })
            dependencies["schema_proposal"] = []
        
        # Stage 2: Document Analysis (if unstructured pipeline is active)
        if PipelineType.UNSTRUCTURED in pipelines:
            stages.append({
                "stage_id": "document_analysis",
                "agent": "UnstructuredAnalysisAgent",
                "description": "Analyze unstructured documents and determine extraction strategy",
                "inputs": ["unstructured_files", "intent", "output_schema"],
                "outputs": ["document_analysis", "extraction_strategy"]
            })
            dependencies["document_analysis"] = []
        
        # Stage 3: Parallel extraction from both pipelines
        extraction_stage_deps = []
        
        if PipelineType.STRUCTURED in pipelines:
            stages.append({
                "stage_id": "structured_extraction",
                "agent": "StructuredDataExtractionAgent",
                "description": "Extract data from structured sources",
                "inputs": ["proposed_schema", "structured_files", "intent"],
                "outputs": ["structured_output"]
            })
            dependencies["structured_extraction"] = ["schema_proposal"]
            extraction_stage_deps.append("structured_extraction")
        
        if PipelineType.UNSTRUCTURED in pipelines:
            stages.append({
                "stage_id": "unstructured_extraction",
                "agent": "EntityFactsExtractionAgent",
                "description": "Extract entities and facts from unstructured sources",
                "inputs": ["document_analysis", "extraction_strategy", "intent", "output_schema"],
                "outputs": ["unstructured_output"]
            })
            dependencies["unstructured_extraction"] = ["document_analysis"]
            extraction_stage_deps.append("unstructured_extraction")
        
        # Stage 4: Output Synthesis and QA
        stages.append({
            "stage_id": "output_synthesis",
            "agent": "OutputSynthesisQAAgent",
            "description": "Merge outputs, validate quality, and handle feedback",
            "inputs": ["structured_output", "unstructured_output", "previous_output", "output_schema"],
            "outputs": ["final_output", "validation_result"]
        })
        dependencies["output_synthesis"] = extraction_stage_deps
        
        # Create execution plan
        execution_plan = ExecutionPlan(
            request_id=request_id,
            intent=intent_analysis,
            pipelines=pipelines,
            dependencies=dependencies,
            stages=stages
        )
        
        logger.info(
            f"Created execution plan with {len(stages)} stages for pipelines: "
            f"{[p.value for p in pipelines]}"
        )
        
        return execution_plan


class IntentAnalysisAgent(ObservableAgent):
    """Intent Analysis Agent (Orchestrator) for coordinating multi-agent workflows.
    
    This agent analyzes user requests, creates execution plans, and orchestrates
    the execution of specialized agents to fulfill extraction requests.
    
    Requirements: 2.1, 2.2, 2.3, 2.4, 10.1, 14.2
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        error_handler: Optional[ErrorHandler] = None
    ):
        """Initialize the Intent Analysis Agent.
        
        Args:
            llm_provider: LLM provider for intent analysis
            error_handler: Error handler for retry logic (creates default if None)
        """
        super().__init__(agent_name="IntentAnalysisAgent")
        
        self.llm = llm_provider
        self.error_handler = error_handler or ErrorHandler()
        
        # Initialize tools
        self.intent_parser = IntentParserTool(llm_provider)
        self.schema_analyzer = SchemaAnalyzerTool(llm_provider)
        self.execution_planner = ExecutionPlannerTool(llm_provider)
        
        # Execution state
        self.current_plan: Optional[ExecutionPlan] = None
        
        logger.info("Initialized IntentAnalysisAgent (Orchestrator)")
    
    async def _execute(self, request: RequestSchema) -> ExecutionPlan:
        """Execute intent analysis to create an execution plan.
        
        This is the main entry point called by ObservableAgent.execute().
        
        Args:
            request: Validated request schema
            
        Returns:
            ExecutionPlan for orchestrating agents
            
        Raises:
            ValidationError: If request cannot be analyzed
            ExtractorError: If intent analysis fails
        """
        return await self.analyze_request(request)
    
    async def analyze_request(self, request: RequestSchema) -> ExecutionPlan:
        """Analyze request to parse intent and create execution plan.
        
        Requirements: 2.1, 2.2, 2.3
        
        Args:
            request: Validated request schema
            
        Returns:
            ExecutionPlan with stages and dependencies
            
        Raises:
            ValidationError: If request cannot be analyzed
            ExtractorError: If intent analysis fails
        """
        async with self.trace_operation("analyze_request"):
            try:
                # Step 1: Parse user intent
                self.logger.info("Parsing user intent")
                intent_analysis = await self.error_handler.execute_with_retry(
                    self.intent_parser.parse_intent,
                    user_intent=request.user_intent,
                    output_schema=request.desired_output_schema,
                    additional_instructions=request.additional_markdown_instructions,
                    operation_name="parse_intent"
                )
                
                # Step 2: Analyze output schema
                self.logger.info("Analyzing output schema")
                schema_analysis = await self.error_handler.execute_with_retry(
                    self.schema_analyzer.analyze_schema,
                    desired_schema=request.desired_output_schema,
                    optional_schema=request.optional_output_schema,
                    operation_name="analyze_schema"
                )
                
                # Step 3: Determine which pipelines to activate
                self.logger.info("Determining required pipelines")
                pipelines = self._determine_pipelines(request)
                
                # Step 4: Create execution plan
                self.logger.info("Creating execution plan")
                execution_plan = self.execution_planner.create_execution_plan(
                    request_id=request.request_id,
                    intent_analysis=intent_analysis,
                    schema_analysis=schema_analysis,
                    pipelines=pipelines,
                    has_previous_output=bool(request.previous_output_data)
                )
                
                # Store current plan
                self.current_plan = execution_plan
                
                self.logger.info(
                    f"Successfully created execution plan for request {request.request_id}"
                )
                
                return execution_plan
                
            except Exception as e:
                self.logger.error(f"Failed to analyze request: {e}")
                raise ExtractorError(f"Intent analysis failed: {str(e)}") from e
    
    def _determine_pipelines(self, request: RequestSchema) -> List[PipelineType]:
        """Determine which pipelines to activate based on available inputs.
        
        Requirements: 2.2, 2.3
        
        Args:
            request: Request schema with input file paths
            
        Returns:
            List of pipeline types to execute
        """
        pipelines = []
        
        # Check for structured data inputs
        has_structured = (
            bool(request.structured_input_file_paths_csv) or
            bool(request.structured_input_file_paths_json)
        )
        
        # Check for unstructured data inputs
        has_unstructured = bool(request.unstructured_input_file_paths)
        
        if has_structured:
            pipelines.append(PipelineType.STRUCTURED)
            self.logger.info("Activated STRUCTURED pipeline")
        
        if has_unstructured:
            pipelines.append(PipelineType.UNSTRUCTURED)
            self.logger.info("Activated UNSTRUCTURED pipeline")
        
        if not pipelines:
            raise ValidationError(
                "No valid input sources found. At least one of structured or "
                "unstructured input files must be provided."
            )
        
        return pipelines
    
    def _build_dependency_graph(self, execution_plan: ExecutionPlan) -> Dict[str, List[str]]:
        """Build task dependency graph (DAG) from execution plan.
        
        Requirements: 2.3
        
        Args:
            execution_plan: Execution plan with stages
            
        Returns:
            Dependency graph mapping stage IDs to their dependencies
        """
        # The dependency graph is already built in the execution plan
        # This method provides access to it and can validate it
        
        dependency_graph = execution_plan.dependencies
        
        # Validate that all dependencies exist
        stage_ids = {stage["stage_id"] for stage in execution_plan.stages}
        
        for stage_id, deps in dependency_graph.items():
            if stage_id not in stage_ids:
                raise ValidationError(
                    f"Dependency graph references unknown stage: {stage_id}"
                )
            
            for dep in deps:
                if dep not in stage_ids:
                    raise ValidationError(
                        f"Stage {stage_id} depends on unknown stage: {dep}"
                    )
        
        self.logger.debug(f"Validated dependency graph with {len(stage_ids)} stages")
        
        return dependency_graph
    
    def get_current_plan(self) -> Optional[ExecutionPlan]:
        """Get the current execution plan.
        
        Returns:
            Current execution plan or None if not set
        """
        return self.current_plan


    async def orchestrate(
        self,
        execution_plan: ExecutionPlan,
        agent_registry: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Orchestrate agent execution according to the execution plan.
        
        Executes agents in stages based on dependency resolution, handles
        agent communication via message passing, and manages failures with retries.
        
        Requirements: 2.4, 10.1, 14.2
        
        Args:
            execution_plan: Execution plan with stages and dependencies
            agent_registry: Optional registry of agent instances (for future use)
            
        Returns:
            Dictionary containing results from all stages
            
        Raises:
            ExtractorError: If orchestration fails
        """
        async with self.trace_operation("orchestrate"):
            self.logger.info(
                f"Starting orchestration for request {execution_plan.request_id}"
            )
            
            # Build dependency graph
            dependency_graph = self._build_dependency_graph(execution_plan)
            
            # Track stage results and completion status
            stage_results: Dict[str, Any] = {}
            completed_stages: set = set()
            failed_stages: set = set()
            
            try:
                # Execute stages in dependency order
                while len(completed_stages) < len(execution_plan.stages):
                    # Find stages that can be executed (all dependencies met)
                    ready_stages = self._get_ready_stages(
                        execution_plan.stages,
                        dependency_graph,
                        completed_stages,
                        failed_stages
                    )
                    
                    if not ready_stages:
                        # Check if we're stuck due to failures
                        if failed_stages:
                            raise ExtractorError(
                                f"Cannot proceed: stages {failed_stages} failed and "
                                f"remaining stages depend on them"
                            )
                        else:
                            # This shouldn't happen with a valid DAG
                            raise ExtractorError(
                                "Circular dependency detected in execution plan"
                            )
                    
                    # Execute ready stages (can be parallelized in future)
                    for stage in ready_stages:
                        stage_id = stage["stage_id"]
                        
                        try:
                            self.logger.info(
                                f"Executing stage: {stage_id} ({stage['agent']})"
                            )
                            
                            # Execute stage with retry logic
                            result = await self._execute_stage(
                                stage,
                                stage_results,
                                execution_plan
                            )
                            
                            stage_results[stage_id] = result
                            completed_stages.add(stage_id)
                            
                            self.logger.info(f"Stage {stage_id} completed successfully")
                            
                        except Exception as e:
                            self.logger.error(
                                f"Stage {stage_id} failed: {e}",
                                exc_info=True
                            )
                            failed_stages.add(stage_id)
                            
                            # Store error in results
                            stage_results[stage_id] = {
                                "error": str(e),
                                "error_type": type(e).__name__
                            }
                
                self.logger.info(
                    f"Orchestration completed: {len(completed_stages)} stages succeeded, "
                    f"{len(failed_stages)} stages failed"
                )
                
                return {
                    "request_id": execution_plan.request_id,
                    "stage_results": stage_results,
                    "completed_stages": list(completed_stages),
                    "failed_stages": list(failed_stages),
                    "success": len(failed_stages) == 0
                }
                
            except Exception as e:
                self.logger.error(f"Orchestration failed: {e}")
                raise ExtractorError(f"Orchestration failed: {str(e)}") from e
    
    def _get_ready_stages(
        self,
        stages: List[Dict[str, Any]],
        dependency_graph: Dict[str, List[str]],
        completed_stages: set,
        failed_stages: set
    ) -> List[Dict[str, Any]]:
        """Get stages that are ready to execute (all dependencies met).
        
        Args:
            stages: List of all stages
            dependency_graph: Stage dependencies
            completed_stages: Set of completed stage IDs
            failed_stages: Set of failed stage IDs
            
        Returns:
            List of stages ready for execution
        """
        ready = []
        
        for stage in stages:
            stage_id = stage["stage_id"]
            
            # Skip if already completed or failed
            if stage_id in completed_stages or stage_id in failed_stages:
                continue
            
            # Check if all dependencies are met
            dependencies = dependency_graph.get(stage_id, [])
            
            # Stage is ready if all dependencies are completed
            if all(dep in completed_stages for dep in dependencies):
                ready.append(stage)
        
        return ready
    
    async def _execute_stage(
        self,
        stage: Dict[str, Any],
        stage_results: Dict[str, Any],
        execution_plan: ExecutionPlan
    ) -> Dict[str, Any]:
        """Execute a single stage with error handling and retries.
        
        Requirements: 2.4, 10.1
        
        Args:
            stage: Stage configuration
            stage_results: Results from previous stages
            execution_plan: Full execution plan
            
        Returns:
            Stage execution result
            
        Raises:
            ExtractorError: If stage execution fails after retries
        """
        stage_id = stage["stage_id"]
        agent_name = stage["agent"]
        
        async with self.trace_operation(f"execute_stage_{stage_id}"):
            # Prepare stage inputs from previous results
            stage_inputs = self._prepare_stage_inputs(
                stage,
                stage_results,
                execution_plan
            )
            
            # Execute stage with retry logic
            try:
                result = await self.error_handler.execute_with_retry(
                    self._call_agent,
                    agent_name=agent_name,
                    stage_id=stage_id,
                    inputs=stage_inputs,
                    operation_name=f"stage_{stage_id}",
                    circuit_breaker_name=agent_name
                )
                
                return result
                
            except Exception as e:
                self.logger.error(
                    f"Stage {stage_id} failed after retries: {e}"
                )
                raise ExtractorError(
                    f"Stage {stage_id} ({agent_name}) failed: {str(e)}"
                ) from e
    
    def _prepare_stage_inputs(
        self,
        stage: Dict[str, Any],
        stage_results: Dict[str, Any],
        execution_plan: ExecutionPlan
    ) -> Dict[str, Any]:
        """Prepare inputs for a stage from previous stage results.
        
        Args:
            stage: Stage configuration
            stage_results: Results from previous stages
            execution_plan: Full execution plan
            
        Returns:
            Dictionary of inputs for the stage
        """
        inputs = {
            "stage_id": stage["stage_id"],
            "intent": execution_plan.intent,
            "request_id": execution_plan.request_id
        }
        
        # Add outputs from dependency stages
        dependencies = execution_plan.dependencies.get(stage["stage_id"], [])
        for dep_stage_id in dependencies:
            if dep_stage_id in stage_results:
                inputs[dep_stage_id] = stage_results[dep_stage_id]
        
        return inputs
    
    async def _call_agent(
        self,
        agent_name: str,
        stage_id: str,
        inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call an agent to execute a stage.
        
        This is a placeholder that will be replaced with actual agent calls
        when agents are implemented. For now, it simulates agent execution.
        
        Requirements: 2.4, 14.2
        
        Args:
            agent_name: Name of the agent to call
            stage_id: Stage identifier
            inputs: Input data for the agent
            
        Returns:
            Agent execution result
        """
        self.logger.info(
            f"Calling agent {agent_name} for stage {stage_id}"
        )
        
        # TODO: Replace with actual agent registry lookup and execution
        # For now, return a placeholder result
        
        # This will be implemented when individual agents are created
        # The actual implementation will:
        # 1. Look up the agent instance from a registry
        # 2. Serialize inputs to Redis message format
        # 3. Call the agent's execute method
        # 4. Deserialize and return the result
        
        result = {
            "agent": agent_name,
            "stage_id": stage_id,
            "status": "placeholder",
            "message": f"Agent {agent_name} not yet implemented"
        }
        
        self.logger.warning(
            f"Agent {agent_name} called but not yet implemented. "
            "Returning placeholder result."
        )
        
        return result
