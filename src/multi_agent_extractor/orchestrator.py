"""Multi-Agent Orchestrator for coordinating the complete extraction pipeline.

This module wires together all agents to execute end-to-end data extraction
from structured and unstructured sources.

Requirements: 2.4, 10.1, 14.2
"""

import logging
from typing import Dict, Any, Optional, List
import asyncio

from .models.schemas import RequestSchema, ResponseSchema, ResponseStatus
from .models.agent_models import ExecutionPlan, PipelineType
from .llm.factory import LLMProviderFactory
from .llm.provider import LLMProvider
from .agents import (
    IntentAnalysisAgent,
    SchemaProposalAgent,
    StructuredDataExtractionAgent,
    UnstructuredAnalysisAgent,
    EntityFactsExtractionAgent,
    OutputSynthesisQAAgent,
)
from .utils.error_handler import ErrorHandler
from .utils.exceptions import ExtractorError, ValidationError

logger = logging.getLogger(__name__)


class MultiAgentOrchestrator:
    """Orchestrator that coordinates all agents for end-to-end extraction.
    
    This class initializes all agent instances and manages the complete
    pipeline execution from request to final response.
    
    Requirements: 2.4, 10.1, 14.2
    """
    
    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        error_handler: Optional[ErrorHandler] = None,
        redact_pii: bool = False,
        max_feedback_iterations: int = 3
    ):
        """Initialize the orchestrator with all agents.
        
        Args:
            llm_provider: LLM provider (uses config default if None)
            error_handler: Error handler for retry logic
            redact_pii: Whether to redact PII in outputs
            max_feedback_iterations: Maximum feedback loop iterations
        """
        # Initialize LLM provider
        if llm_provider is None:
            llm_provider = LLMProviderFactory.create_provider()
        self.llm_provider = llm_provider
        
        # Initialize error handler
        self.error_handler = error_handler or ErrorHandler()
        
        # Initialize all agents
        logger.info("Initializing Multi-Agent Orchestrator")
        
        self.intent_agent = IntentAnalysisAgent(
            llm_provider=llm_provider,
            error_handler=self.error_handler
        )
        
        self.schema_proposal_agent = SchemaProposalAgent(
            llm_provider=llm_provider
        )
        
        self.structured_extraction_agent = StructuredDataExtractionAgent()
        
        self.unstructured_analysis_agent = UnstructuredAnalysisAgent(
            llm_provider=llm_provider
        )
        
        self.entity_facts_agent = EntityFactsExtractionAgent(
            llm_provider=llm_provider
        )
        
        self.output_synthesis_agent = OutputSynthesisQAAgent(
            llm_provider=llm_provider,
            redact_pii=redact_pii,
            max_feedback_iterations=max_feedback_iterations
        )
        
        # Create agent registry for orchestration
        self.agent_registry = {
            "IntentAnalysisAgent": self.intent_agent,
            "SchemaProposalAgent": self.schema_proposal_agent,
            "StructuredDataExtractionAgent": self.structured_extraction_agent,
            "UnstructuredAnalysisAgent": self.unstructured_analysis_agent,
            "EntityFactsExtractionAgent": self.entity_facts_agent,
            "OutputSynthesisQAAgent": self.output_synthesis_agent,
        }
        
        logger.info(f"Initialized orchestrator with {len(self.agent_registry)} agents")
    
    async def execute_request(
        self,
        request: RequestSchema,
        feedback_iteration: int = 0
    ) -> ResponseSchema:
        """Execute complete extraction pipeline for a request.
        
        This is the main entry point that runs the full pipeline:
        1. Intent Analysis - parse intent and create execution plan
        2. Schema Proposal - analyze structured data schemas
        3. Structured Extraction - extract from CSV/JSON files
        4. Unstructured Analysis - analyze PDF/DOCX files
        5. Entity Extraction - extract entities and facts
        6. Output Synthesis - merge, validate, and QA
        
        Args:
            request: Validated request schema
            feedback_iteration: Current feedback iteration (for retry logic)
            
        Returns:
            ResponseSchema with extraction results
            
        Raises:
            ExtractorError: If pipeline execution fails
        """
        logger.info(f"Starting pipeline execution for request {request.request_id}")
        
        try:
            # Stage 1: Intent Analysis and Planning
            logger.info("Stage 1: Intent Analysis")
            execution_plan = await self.intent_agent.execute(
                request_id=request.request_id,
                request=request
            )
            
            # Initialize results storage
            pipeline_results = {
                "structured_output": {},
                "unstructured_output": {},
            }
            
            # Stage 2 & 3: Execute pipelines based on plan
            if PipelineType.STRUCTURED in execution_plan.pipelines:
                logger.info("Executing Structured Data Pipeline")
                pipeline_results["structured_output"] = await self._execute_structured_pipeline(
                    request, execution_plan
                )
            
            if PipelineType.UNSTRUCTURED in execution_plan.pipelines:
                logger.info("Executing Unstructured Data Pipeline")
                pipeline_results["unstructured_output"] = await self._execute_unstructured_pipeline(
                    request, execution_plan
                )
            
            # Stage 4: Output Synthesis and QA
            logger.info("Stage 4: Output Synthesis and Quality Assurance")
            synthesis_result = await self.output_synthesis_agent.execute(
                request_id=request.request_id,
                structured_output=pipeline_results["structured_output"],
                unstructured_output=pipeline_results["unstructured_output"],
                previous_output=request.previous_output_data,
                desired_schema=request.desired_output_schema,
                optional_schema=request.optional_output_schema,
                feedback_iteration=feedback_iteration
            )
            
            # Check if feedback loop is needed
            if synthesis_result.requires_feedback and feedback_iteration < self.output_synthesis_agent.max_feedback_iterations:
                logger.info(f"Feedback loop triggered (iteration {feedback_iteration + 1})")
                # TODO: Implement feedback loop re-execution with refined criteria
                # For now, we'll return the partial result
            
            # Build final response
            status = ResponseStatus.SUCCESS if synthesis_result.validation.is_complete else ResponseStatus.PARTIAL
            
            response = ResponseSchema(
                request_id=request.request_id,
                status=status,
                output_data=synthesis_result.data,
                metadata={
                    "confidence_scores": synthesis_result.confidence,
                    "sources": synthesis_result.sources,
                    "validation": {
                        "complete": synthesis_result.validation.is_complete,
                        "missing_fields": synthesis_result.validation.missing_required_fields,
                        "populated_optional": synthesis_result.validation.populated_optional_fields,
                        "quality_issues": synthesis_result.validation.quality_issues,
                    },
                    "execution_plan": {
                        "pipelines": [p.value for p in execution_plan.pipelines],
                        "stages_executed": len(execution_plan.stages),
                    },
                    "feedback_iteration": feedback_iteration,
                },
                errors=[]
            )
            
            logger.info(f"Pipeline completed successfully for request {request.request_id}")
            return response
            
        except Exception as e:
            logger.error(f"Pipeline execution failed for request {request.request_id}: {e}", exc_info=True)
            
            # Return error response
            return ResponseSchema(
                request_id=request.request_id,
                status=ResponseStatus.ERROR,
                output_data={},
                metadata={
                    "error_type": type(e).__name__,
                    "feedback_iteration": feedback_iteration,
                },
                errors=[str(e)]
            )
    
    async def _execute_structured_pipeline(
        self,
        request: RequestSchema,
        execution_plan: ExecutionPlan
    ) -> Dict[str, Any]:
        """Execute the structured data pipeline.
        
        Args:
            request: Original request
            execution_plan: Execution plan from intent analysis
            
        Returns:
            Extracted data from structured sources
        """
        try:
            # Step 1: Schema Proposal
            logger.info("Structured Pipeline - Schema Proposal")
            proposed_schema = await self.schema_proposal_agent.propose_schema(
                csv_files=request.structured_input_file_paths_csv or [],
                json_files=request.structured_input_file_paths_json or [],
                intent=request.user_intent,
                output_schema=request.desired_output_schema
            )
            
            # Step 2: Data Extraction
            logger.info("Structured Pipeline - Data Extraction")
            structured_output = await self.structured_extraction_agent.extract(
                proposed_schema=proposed_schema,
                csv_files=request.structured_input_file_paths_csv or [],
                json_files=request.structured_input_file_paths_json or [],
                intent=request.user_intent,
                output_schema=request.desired_output_schema
            )
            
            return structured_output
            
        except Exception as e:
            logger.error(f"Structured pipeline failed: {e}", exc_info=True)
            # Return empty dict on failure - synthesis agent will handle partial results
            return {}
    
    async def _execute_unstructured_pipeline(
        self,
        request: RequestSchema,
        execution_plan: ExecutionPlan
    ) -> Dict[str, Any]:
        """Execute the unstructured data pipeline.
        
        Args:
            request: Original request
            execution_plan: Execution plan from intent analysis
            
        Returns:
            Extracted data from unstructured sources
        """
        try:
            # Step 1: Document Analysis
            logger.info("Unstructured Pipeline - Document Analysis")
            document_analysis = await self.unstructured_analysis_agent.execute(
                request_id=request.request_id,
                file_paths=request.unstructured_input_file_paths or [],
                intent=request.user_intent,
                output_schema=request.desired_output_schema,
                markdown_instructions=request.additional_markdown_instructions
            )
            
            # Step 2: Entity and Facts Extraction
            logger.info("Unstructured Pipeline - Entity and Facts Extraction")
            
            # Handle Pydantic model or dict
            if hasattr(document_analysis, "documents"):
                documents = document_analysis.documents
            else:
                documents = document_analysis.get("documents", [])
                
            if hasattr(document_analysis, "strategy"):
                strategy = document_analysis.strategy
            else:
                strategy = document_analysis.get("strategy", {})

            unstructured_output = await self.entity_facts_agent.execute(
                request_id=request.request_id,
                documents=documents,
                intent=request.user_intent,
                output_schema=request.desired_output_schema,
                strategy=strategy
            )
            
            return unstructured_output
            
        except Exception as e:
            logger.error(f"Unstructured pipeline failed: {e}", exc_info=True)
            # Return empty dict on failure - synthesis agent will handle partial results
            return {}
    
    def get_agent(self, agent_name: str) -> Any:
        """Get an agent instance by name.
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Agent instance
            
        Raises:
            KeyError: If agent name not found
        """
        return self.agent_registry[agent_name]
