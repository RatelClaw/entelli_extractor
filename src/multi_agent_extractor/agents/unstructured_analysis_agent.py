"""
Unstructured Intent & File Analysis Agent.

This agent analyzes unstructured documents (PDF, DOCX) and determines
the optimal extraction strategy based on user intent and document characteristics.

Requirements: 5.1, 5.2, 5.3, 5.4, 5.5
"""

import logging
from typing import List, Dict, Any, Optional
import json

from ..llm.provider import LLMProvider
from ..models.agent_models import (
    Document,
    DocumentAnalysis,
    ExtractionStrategy,
    ExtractionMethod
)
from ..tools.document_tools import (
    DocumentParserTool,
    DocumentClassifierTool,
    RelevanceRankerTool
)
from ..observability.observable_agent import ObservableAgent

logger = logging.getLogger(__name__)


class UnstructuredAnalysisAgent(ObservableAgent):
    """
    Agent for analyzing unstructured documents and determining extraction strategies.
    
    This agent:
    1. Parses unstructured files (PDF, DOCX)
    2. Classifies document structure
    3. Ranks documents by relevance to intent
    4. Determines optimal extraction strategy using LLM
    
    Requirements: 5.1, 5.2, 5.3, 5.4, 5.5
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the Unstructured Analysis Agent.
        
        Args:
            llm_provider: LLM provider for intent analysis and strategy determination
        """
        super().__init__(agent_name="UnstructuredAnalysisAgent")
        self.llm_provider = llm_provider
        self.doc_parser = DocumentParserTool()
        self.doc_classifier = DocumentClassifierTool()
        
        # For embeddings, try to use the main provider, but fallback to HF/Gemini if needed
        # (e.g., when using Groq which doesn't support embeddings)
        embedding_provider = self._get_embedding_provider(llm_provider)
        self.relevance_ranker = RelevanceRankerTool(embedding_provider)
    
    def _get_embedding_provider(self, llm_provider: LLMProvider) -> LLMProvider:
        """Get an embedding-capable provider, checking HF -> Gemini -> Cohere."""
        from ..llm.factory import LLMProviderFactory
        from ..config import get_config
        
        # Check if the current provider supports embeddings
        # We do this by checking the provider name
        provider_name = llm_provider.get_provider_name()
        
        if provider_name == "groq":
            logger.info("Groq provider doesn't support embeddings, looking for fallback...")
            config = get_config()
            
            # 1. Try HuggingFace (Preferred: Reliable & Fast)
            if config.hf_token:
                logger.info("Using HuggingFace for document ranking")
                try:
                    return LLMProviderFactory.create_provider("huggingface", config)
                except Exception as e:
                    logger.warning(f"Failed to create HuggingFace fallback: {e}")
            
            # 2. Try Gemini (Fallback: Might be rate limited)
            if config.gemini_api_key or config.google_api_key:
                logger.info("Using Gemini for document ranking (Backup)")
                try:
                    # Ensure key mapping if needed
                    if not config.gemini_api_key:
                        config.gemini_api_key = config.google_api_key
                    return LLMProviderFactory.create_provider("gemini", config)
                except Exception as e:
                    logger.warning(f"Failed to create Gemini fallback: {e}")
            
            # 3. Try Cohere (Last Resort: DNS issues observed)
            if config.cohere_api_key:
                logger.info("Using Cohere for document ranking (Backup)")
                try:
                    return LLMProviderFactory.create_provider("cohere", config)
                except Exception as e:
                    logger.warning(f"Failed to create Cohere fallback: {e}")
            
            logger.warning("No suitable embedding provider found (HF, Gemini, or Cohere).")
            return llm_provider
        
        # Provider supports embeddings, use it
        return llm_provider
    
    async def _execute(self, *args, **kwargs) -> DocumentAnalysis:
        """
        Execute the agent's core logic (required by ObservableAgent).
        
        This delegates to analyze_documents for the actual work.
        """
        return await self.analyze_documents(*args, **kwargs)
    
    async def analyze_documents(
        self,
        file_paths: List[str],
        intent: str,
        output_schema: Dict[str, Any],
        markdown_instructions: Optional[str] = None
    ) -> DocumentAnalysis:
        """
        Analyze unstructured documents and determine extraction strategy.
        
        Args:
            file_paths: List of paths to unstructured files
            intent: User intent description
            output_schema: Desired output schema
            markdown_instructions: Optional additional instructions
            
        Returns:
            DocumentAnalysis with ranked documents and extraction strategy
            
        Requirements: 5.1, 5.2, 5.3, 5.4, 5.5
        """
        logger.info(f"Analyzing {len(file_paths)} unstructured documents")
        
        # Step 1: Parse all documents (Requirement 5.1)
        documents = []
        for file_path in file_paths:
            try:
                doc = self.doc_parser.parse(file_path)
                documents.append(doc)
                logger.info(f"Parsed document: {file_path} ({doc.doc_type})")
            except Exception as e:
                logger.error(f"Failed to parse {file_path}: {e}")
                continue
        
        if not documents:
            raise ValueError("No documents could be parsed successfully")
        
        # Step 2: Classify document structures (Requirement 5.2)
        for doc in documents:
            classification = self.doc_classifier.classify(doc)
            doc.metadata['classification'] = classification
            logger.info(f"Classified {doc.path}: {classification['structure_type']}")
        
        # Step 3: Rank documents by relevance (Requirement 5.3)
        ranked_documents = await self.relevance_ranker.rank_documents(
            documents=documents,
            intent=intent
        )
        
        logger.info(f"Ranked documents by relevance:")
        for i, doc in enumerate(ranked_documents[:5]):  # Log top 5
            logger.info(f"  {i+1}. {doc.path} (score: {doc.relevance_score:.3f})")
        
        # Step 4: Determine extraction strategy (Requirement 5.4, 5.5)
        strategy = await self.determine_strategy(
            documents=ranked_documents,
            intent=intent,
            output_schema=output_schema,
            markdown_instructions=markdown_instructions
        )
        
        return DocumentAnalysis(
            documents=ranked_documents,
            strategy=strategy
        )
    
    async def determine_strategy(
        self,
        documents: List[Document],
        intent: str,
        output_schema: Dict[str, Any],
        markdown_instructions: Optional[str] = None
    ) -> ExtractionStrategy:
        """
        Determine the optimal extraction strategy using LLM analysis.
        
        Args:
            documents: List of ranked documents
            intent: User intent description
            output_schema: Desired output schema
            markdown_instructions: Optional additional instructions
            
        Returns:
            ExtractionStrategy with methods and parameters
            
        Requirements: 5.4, 5.5
        """
        logger.info("Determining extraction strategy using LLM")
        
        # Prepare document summaries for LLM
        doc_summaries = []
        for i, doc in enumerate(documents[:10]):  # Limit to top 10 for context
            summary = {
                'index': i,
                'path': doc.path,
                'type': doc.doc_type.value,
                'relevance_score': doc.relevance_score,
                'structure': doc.metadata.get('classification', {}).get('structure_type', 'unknown'),
                'preview': doc.content[:500] + '...' if len(doc.content) > 500 else doc.content
            }
            doc_summaries.append(summary)
        
        # Build prompt for LLM
        prompt = self._build_strategy_prompt(
            doc_summaries=doc_summaries,
            intent=intent,
            output_schema=output_schema,
            markdown_instructions=markdown_instructions
        )
        
        # Get strategy from LLM
        try:
            response = await self.llm_provider.generate(
                prompt=prompt,
                temperature=0.3,  # Lower temperature for more consistent strategies
                max_tokens=2000
            )
            
            # Parse LLM response
            strategy = self._parse_strategy_response(response)
            
            logger.info(f"Determined strategy: methods={strategy.methods}, priority={strategy.priority}")
            return strategy
        
        except Exception as e:
            logger.error(f"Failed to determine strategy with LLM: {e}")
            # Fallback to default strategy
            return self._get_default_strategy(documents)
    
    def _build_strategy_prompt(
        self,
        doc_summaries: List[Dict[str, Any]],
        intent: str,
        output_schema: Dict[str, Any],
        markdown_instructions: Optional[str]
    ) -> str:
        """Build prompt for LLM to determine extraction strategy."""
        
        prompt = f"""You are an expert at analyzing documents and determining optimal data extraction strategies.

USER INTENT:
{intent}

DESIRED OUTPUT SCHEMA:
{json.dumps(output_schema, indent=2)}

AVAILABLE DOCUMENTS:
{json.dumps(doc_summaries, indent=2)}

"""
        
        if markdown_instructions:
            prompt += f"""
ADDITIONAL INSTRUCTIONS:
{markdown_instructions}

"""
        
        prompt += """
Based on the user intent, output schema, and available documents, determine the optimal extraction strategy.

AVAILABLE EXTRACTION METHODS:
1. direct_entity_match - Use NER to extract named entities and match directly to output fields
2. semantic_search - Use vector similarity to find relevant content chunks
3. chain_of_thought - Use LLM reasoning to extract complex information
4. structured_query - For documents with tabular data
5. fuzzy_match - For matching entities with variations in naming

Respond with a JSON object in the following format:
{
  "methods": ["method1", "method2", "method3"],
  "priority": ["doc_index1", "doc_index2", "doc_index3"],
  "parameters": {
    "semantic_search_top_k": 5,
    "fuzzy_match_threshold": 0.85,
    "max_reasoning_iterations": 3
  },
  "reasoning": "Brief explanation of why this strategy was chosen"
}

The "methods" array should list extraction methods in order of preference (try first method, fallback to second, etc.).
The "priority" array should list document indices in order of processing priority.
The "parameters" object should contain method-specific configuration.

Respond with ONLY the JSON object, no additional text.
"""
        
        return prompt
    
    def _parse_strategy_response(self, response: str) -> ExtractionStrategy:
        """Parse LLM response into ExtractionStrategy object."""
        
        try:
            # Extract JSON from response (handle cases where LLM adds extra text)
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON object found in response")
            
            json_str = response[json_start:json_end]
            strategy_dict = json.loads(json_str)
            
            # Convert method strings to ExtractionMethod enums
            methods = []
            for method_str in strategy_dict.get('methods', []):
                try:
                    method = ExtractionMethod(method_str)
                    methods.append(method)
                except ValueError:
                    logger.warning(f"Unknown extraction method: {method_str}")
                    continue
            
            # If no valid methods, use defaults
            if not methods:
                methods = [
                    ExtractionMethod.DIRECT_ENTITY_MATCH,
                    ExtractionMethod.SEMANTIC_SEARCH,
                    ExtractionMethod.CHAIN_OF_THOUGHT
                ]
            
            return ExtractionStrategy(
                methods=methods,
                priority=strategy_dict.get('priority', []),
                parameters=strategy_dict.get('parameters', {})
            )
        
        except Exception as e:
            logger.error(f"Failed to parse strategy response: {e}")
            logger.debug(f"Response was: {response}")
            # Return default strategy on parse failure
            return ExtractionStrategy(
                methods=[
                    ExtractionMethod.DIRECT_ENTITY_MATCH,
                    ExtractionMethod.SEMANTIC_SEARCH,
                    ExtractionMethod.CHAIN_OF_THOUGHT
                ],
                priority=[],
                parameters={}
            )
    
    def _get_default_strategy(self, documents: List[Document]) -> ExtractionStrategy:
        """Get default extraction strategy as fallback."""
        
        # Determine priority based on relevance scores
        priority = [str(i) for i in range(len(documents))]
        
        return ExtractionStrategy(
            methods=[
                ExtractionMethod.DIRECT_ENTITY_MATCH,
                ExtractionMethod.SEMANTIC_SEARCH,
                ExtractionMethod.CHAIN_OF_THOUGHT
            ],
            priority=priority,
            parameters={
                'semantic_search_top_k': 5,
                'fuzzy_match_threshold': 0.85,
                'max_reasoning_iterations': 3
            }
        )
    
    def _classify_document(self, content: str) -> str:
        """
        Classify document type based on content patterns.
        
        This is a simple heuristic-based classification.
        For more sophisticated classification, use the DocumentClassifierTool.
        
        Args:
            content: Document content
            
        Returns:
            Document type classification
        """
        # This method is kept for backward compatibility
        # The actual classification is done by DocumentClassifierTool
        classification = self.doc_classifier.classify(
            Document(path="", content=content, doc_type="unknown")
        )
        return classification.get('structure_type', 'unknown')
