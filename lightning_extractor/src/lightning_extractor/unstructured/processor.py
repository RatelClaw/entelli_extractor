"""
Lightning-fast unstructured document processor with intelligent RAG capabilities.

This module implements the main processor that coordinates document parsing,
chunking, and extraction with size-based strategy selection.
"""

import asyncio
import logging
from typing import AsyncIterator, List, Optional

from ..core.interfaces import BaseExtractor
from ..core.models import ExtractionContext, FieldResult, UnstructuredSource, ChatSource
from .models import ParsedDocument, ProcessingStrategy
from .parser import DocumentParser
from .chunking import ChunkingStrategy
from .rag_engine import RAGEngine

logger = logging.getLogger(__name__)


class LightningUnstructuredProcessor(BaseExtractor):
    """
    Lightning-fast unstructured document processor.
    
    Implements intelligent processing strategy selection:
    - RAG processing for documents > 10MB
    - Direct processing for smaller documents
    - Parallel parsing with streaming results
    """
    
    def __init__(
        self,
        document_parser: DocumentParser,
        chunking_strategy: ChunkingStrategy,
        rag_engine: RAGEngine,
        size_threshold: int = 10_000_000  # 10MB threshold
    ):
        """
        Initialize the unstructured processor.
        
        Args:
            document_parser: Parser for different document formats
            chunking_strategy: Strategy for intelligent document chunking
            rag_engine: RAG engine for large document processing
            size_threshold: Size threshold for RAG vs direct processing
        """
        self.document_parser = document_parser
        self.chunking_strategy = chunking_strategy
        self.rag_engine = rag_engine
        self.size_threshold = size_threshold
        
    def supports_intent(self, intent: str) -> bool:
        """Check if processor supports the given intent."""
        # Supports all intents for unstructured data
        return True
    
    async def extract(self, context: ExtractionContext) -> AsyncIterator[FieldResult]:
        """
        Extract data from unstructured sources with streaming results.
        
        Args:
            context: Extraction context with sources and requirements
            
        Yields:
            FieldResult: Individual field extraction results
        """
        # Get unstructured sources from context
        unstructured_sources = self._get_unstructured_sources(context)
        
        if not unstructured_sources:
            logger.info("No unstructured sources found in context")
            return
        
        logger.info(f"Processing {len(unstructured_sources)} unstructured sources")
        
        # Process documents in parallel
        async for result in self.process_documents(unstructured_sources, context):
            yield result
    
    async def process_documents(
        self,
        documents: List[UnstructuredSource],
        context: ExtractionContext
    ) -> AsyncIterator[FieldResult]:
        """
        Process documents with parallel parsing and streaming results.
        
        Args:
            documents: List of unstructured document sources
            context: Extraction context
            
        Yields:
            FieldResult: Extraction results as they become available
        """
        # Parse documents in parallel
        parsing_tasks = [
            asyncio.create_task(
                self._parse_document_with_error_handling(doc, context)
            )
            for doc in documents
        ]
        
        # Process documents as they become available
        for task in asyncio.as_completed(parsing_tasks):
            try:
                parsed_doc = await task
                if parsed_doc is None:
                    continue
                
                # Determine processing strategy based on document size
                strategy = self._determine_processing_strategy(parsed_doc, context)
                
                logger.info(
                    f"Processing document {parsed_doc.name} "
                    f"({parsed_doc.size} bytes) with {'RAG' if strategy.use_rag else 'direct'} strategy"
                )
                
                # Process based on strategy
                if strategy.use_rag:
                    async for result in self._process_with_rag(parsed_doc, context, strategy):
                        yield result
                else:
                    async for result in self._process_direct(parsed_doc, context, strategy):
                        yield result
                        
            except Exception as e:
                logger.error(f"Error processing document: {e}")
                # Yield error results for all fields
                for field_name in context.output_schema.keys():
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="unstructured_error",
                        error=str(e)
                    )
    
    async def _parse_document_with_error_handling(
        self,
        document: UnstructuredSource,
        context: ExtractionContext
    ) -> Optional[ParsedDocument]:
        """Parse document with comprehensive error handling."""
        try:
            return await self.document_parser.parse(document, context)
        except Exception as e:
            logger.error(f"Failed to parse document {document.source_id}: {e}")
            return None
    
    def _determine_processing_strategy(
        self,
        document: ParsedDocument,
        context: ExtractionContext
    ) -> ProcessingStrategy:
        """
        Determine optimal processing strategy based on document size and context.
        
        Args:
            document: Parsed document
            context: Extraction context
            
        Returns:
            ProcessingStrategy: Optimal processing configuration
        """
        use_rag = document.size > self.size_threshold
        
        # Adjust chunk size based on document size and performance requirements
        if use_rag:
            chunk_size = min(2000, max(500, document.size // 100))
            chunk_overlap = min(400, chunk_size // 5)
        else:
            chunk_size = min(1000, document.size // 10)
            chunk_overlap = min(200, chunk_size // 5)
        
        return ProcessingStrategy(
            use_rag=use_rag,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            respect_boundaries=True,
            extract_tables=True,
            extract_images=False
        )
    
    async def _process_with_rag(
        self,
        document: ParsedDocument,
        context: ExtractionContext,
        strategy: ProcessingStrategy
    ) -> AsyncIterator[FieldResult]:
        """
        Process large document using RAG approach.
        
        Args:
            document: Parsed document
            context: Extraction context
            strategy: Processing strategy
            
        Yields:
            FieldResult: Field extraction results
        """
        try:
            # Chunk document intelligently
            chunks = await self.chunking_strategy.chunk_document(document, strategy)
            document.chunks = chunks
            
            # Index chunks in vector store
            await self.rag_engine.index_document(document)
            
            # Extract each field using RAG
            extraction_tasks = [
                asyncio.create_task(
                    self.rag_engine.extract_field(
                        field_name=field_name,
                        field_spec=field_spec,
                        document=document,
                        context=context
                    )
                )
                for field_name, field_spec in context.output_schema.items()
            ]
            
            # Yield results as they complete
            for task in asyncio.as_completed(extraction_tasks):
                result = await task
                yield result
                
        except Exception as e:
            logger.error(f"RAG processing failed for {document.name}: {e}")
            # Yield error results
            for field_name in context.output_schema.keys():
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source=f"rag_error_{document.name}",
                    error=str(e)
                )
    
    async def _process_direct(
        self,
        document: ParsedDocument,
        context: ExtractionContext,
        strategy: ProcessingStrategy
    ) -> AsyncIterator[FieldResult]:
        """
        Direct processing for smaller documents.
        
        Args:
            document: Parsed document
            context: Extraction context
            strategy: Processing strategy
            
        Yields:
            FieldResult: Field extraction results
        """
        try:
            # Extract all fields in parallel using direct LLM calls
            extraction_tasks = [
                asyncio.create_task(
                    self._extract_field_direct(
                        field_name, field_spec, document, context
                    )
                )
                for field_name, field_spec in context.output_schema.items()
            ]
            
            # Yield results as they complete
            for task in asyncio.as_completed(extraction_tasks):
                result = await task
                yield result
                
        except Exception as e:
            logger.error(f"Direct processing failed for {document.name}: {e}")
            # Yield error results
            for field_name in context.output_schema.keys():
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source=f"direct_error_{document.name}",
                    error=str(e)
                )
    
    async def _extract_field_direct(
        self,
        field_name: str,
        field_spec: any,
        document: ParsedDocument,
        context: ExtractionContext
    ) -> FieldResult:
        """
        Extract single field using direct LLM processing.
        
        Args:
            field_name: Name of field to extract
            field_spec: Field specification from schema
            document: Parsed document
            context: Extraction context
            
        Returns:
            FieldResult: Extraction result for the field
        """
        try:
            # Use RAG engine for direct extraction (it handles both RAG and direct modes)
            return await self.rag_engine.extract_field(
                field_name=field_name,
                field_spec=field_spec,
                document=document,
                context=context,
                use_rag=False  # Force direct mode
            )
        except Exception as e:
            logger.error(f"Direct field extraction failed for {field_name}: {e}")
            return FieldResult(
                field_name=field_name,
                data=None,
                confidence=0.0,
                source=f"direct_{document.name}",
                error=str(e)
            )
    
    async def process_chat_sources(
        self,
        chat_sources: List[ChatSource],
        context: ExtractionContext
    ) -> AsyncIterator[FieldResult]:
        """
        Process chat data sources with entity extraction.
        
        Args:
            chat_sources: List of chat data sources
            context: Extraction context
            
        Yields:
            FieldResult: Extraction results from chat data
        """
        if not chat_sources:
            logger.info("No chat sources found")
            return
        
        logger.info(f"Processing {len(chat_sources)} chat sources")
        
        # Process chat sources in parallel
        processing_tasks = [
            asyncio.create_task(
                self._process_single_chat_source(source, context)
            )
            for source in chat_sources
        ]
        
        # Yield results as they complete
        for task in asyncio.as_completed(processing_tasks):
            try:
                results = await task
                for result in results:
                    yield result
            except Exception as e:
                logger.error(f"Error processing chat source: {e}")
                # Yield error results for all fields
                for field_name in context.output_schema.keys():
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="chat_error",
                        error=str(e)
                    )
    
    async def _process_single_chat_source(
        self,
        source: ChatSource,
        context: ExtractionContext
    ) -> List[FieldResult]:
        """Process a single chat data source."""
        try:
            # Parse chat data as document
            parsed_doc = await self.document_parser.parse_chat_data(source, context)
            
            # Process using direct extraction (chat data is typically smaller)
            strategy = ProcessingStrategy(
                use_rag=False,  # Chat data typically doesn't need RAG
                chunk_size=1000,
                chunk_overlap=100,
                respect_boundaries=True
            )
            
            results = []
            async for result in self._process_direct(parsed_doc, context, strategy):
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to process chat source {source.source_id}: {e}")
            return [
                FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source=f"chat_error_{source.source_id}",
                    error=str(e)
                )
                for field_name in context.output_schema.keys()
            ]
    
    def _get_unstructured_sources(self, context: ExtractionContext) -> List[UnstructuredSource]:
        """Extract unstructured sources from context."""
        # This would typically be passed in the context or extracted from request
        # For now, return empty list - this will be populated by the orchestrator
        return []