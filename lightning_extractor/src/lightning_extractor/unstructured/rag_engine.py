"""
RAG (Retrieval-Augmented Generation) engine with ChromaDB vector store.

This module implements intelligent document processing using vector similarity
search and LLM-based extraction for large documents.
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from ..core.models import ExtractionContext, FieldResult
from ..llm.provider import LLMProvider
from .models import ParsedDocument, DocumentChunk, ExtractionTask

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB-based vector store for document embeddings.
    
    Handles embedding storage, retrieval, and caching for RAG operations.
    """
    
    def __init__(self, collection_name: str = "lightning_extractor"):
        """
        Initialize vector store with ChromaDB.
        
        Args:
            collection_name: Name of the ChromaDB collection
        """
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self._embedding_cache = {}
    
    async def initialize(self):
        """Initialize ChromaDB client and collection."""
        try:
            import chromadb
            from chromadb.config import Settings
            
            # Initialize ChromaDB client
            self.client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory="./chroma_db"
            ))
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Using existing ChromaDB collection: {self.collection_name}")
            except Exception:
                self.collection = self.client.create_collection(name=self.collection_name)
                logger.info(f"Created new ChromaDB collection: {self.collection_name}")
                
        except ImportError:
            logger.error("ChromaDB not available. Install with: pip install chromadb")
            raise ValueError("ChromaDB is required for RAG functionality")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    async def add_chunks(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]]
    ):
        """
        Add document chunks with embeddings to vector store.
        
        Args:
            chunks: List of document chunks
            embeddings: Corresponding embeddings for chunks
        """
        if not self.collection:
            await self.initialize()
        
        # Prepare data for ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]
        
        # Add to collection
        self.collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )
        
        # Cache embeddings
        for chunk, embedding in zip(chunks, embeddings):
            self._embedding_cache[chunk.chunk_id] = embedding
        
        logger.info(f"Added {len(chunks)} chunks to vector store")
    
    async def search_similar(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        document_filter: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Search for similar chunks using vector similarity.
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            document_filter: Optional metadata filter
            
        Returns:
            List of (chunk, similarity_score) tuples
        """
        if not self.collection:
            await self.initialize()
        
        # Build where clause for filtering
        where_clause = document_filter if document_filter else None
        
        # Search similar chunks
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_clause
        )
        
        # Convert results to DocumentChunk objects
        similar_chunks = []
        for i, (doc_id, document, metadata, distance) in enumerate(zip(
            results['ids'][0],
            results['documents'][0], 
            results['metadatas'][0],
            results['distances'][0]
        )):
            # Create DocumentChunk from stored data
            chunk = DocumentChunk(
                chunk_id=doc_id,
                content=document,
                chunk_type=metadata.get('chunk_type', 'paragraph'),
                start_position=metadata.get('start_position', 0),
                end_position=metadata.get('end_position', len(document)),
                metadata=metadata,
                embedding=self._embedding_cache.get(doc_id)
            )
            
            # Convert distance to similarity score (ChromaDB uses L2 distance)
            similarity = 1.0 / (1.0 + distance)
            similar_chunks.append((chunk, similarity))
        
        return similar_chunks
    
    def get_cached_embedding(self, chunk_id: str) -> Optional[List[float]]:
        """Get cached embedding for chunk."""
        return self._embedding_cache.get(chunk_id)


class RAGEngine:
    """
    RAG engine for intelligent document processing and field extraction.
    
    Combines vector similarity search with LLM-based extraction for
    accurate and efficient processing of large documents.
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        vector_store: Optional[VectorStore] = None,
        similarity_threshold: float = 0.7,
        max_context_chunks: int = 5
    ):
        """
        Initialize RAG engine.
        
        Args:
            llm_provider: LLM provider for embeddings and generation
            vector_store: Vector store for embeddings (creates default if None)
            similarity_threshold: Minimum similarity for chunk relevance
            max_context_chunks: Maximum chunks to include in context
        """
        self.llm_provider = llm_provider
        self.vector_store = vector_store or VectorStore()
        self.similarity_threshold = similarity_threshold
        self.max_context_chunks = max_context_chunks
        self._initialized = False
    
    async def initialize(self):
        """Initialize RAG engine components."""
        if not self._initialized:
            await self.vector_store.initialize()
            self._initialized = True
    
    async def index_document(self, document: ParsedDocument):
        """
        Index document chunks in vector store.
        
        Args:
            document: Parsed document with chunks to index
        """
        if not self._initialized:
            await self.initialize()
        
        if not document.chunks:
            logger.warning(f"No chunks found for document {document.name}")
            return
        
        logger.info(f"Indexing {len(document.chunks)} chunks for document {document.name}")
        
        # Generate embeddings for chunks that don't have them
        chunks_to_embed = []
        embeddings_to_generate = []
        
        for chunk in document.chunks:
            if chunk.embedding is None:
                # Check cache first
                cached_embedding = self.vector_store.get_cached_embedding(chunk.chunk_id)
                if cached_embedding:
                    chunk.embedding = cached_embedding
                else:
                    chunks_to_embed.append(chunk)
                    embeddings_to_generate.append(chunk.content)
        
        # Generate embeddings for uncached chunks
        if embeddings_to_generate:
            logger.info(f"Generating embeddings for {len(embeddings_to_generate)} chunks")
            embeddings = await self.llm_provider.embed_batch(embeddings_to_generate)
            
            # Assign embeddings to chunks
            for chunk, embedding in zip(chunks_to_embed, embeddings):
                chunk.embedding = embedding
        
        # Add all chunks to vector store
        all_embeddings = [chunk.embedding for chunk in document.chunks]
        await self.vector_store.add_chunks(document.chunks, all_embeddings)
        
        logger.info(f"Successfully indexed document {document.name}")
    
    async def extract_field(
        self,
        field_name: str,
        field_spec: Any,
        document: ParsedDocument,
        context: ExtractionContext,
        use_rag: bool = True
    ) -> FieldResult:
        """
        Extract specific field from document using RAG or direct processing.
        
        Args:
            field_name: Name of field to extract
            field_spec: Field specification from schema
            document: Document to extract from
            context: Extraction context
            use_rag: Whether to use RAG (True) or direct processing (False)
            
        Returns:
            FieldResult: Extraction result for the field
        """
        start_time = time.time()
        
        try:
            if use_rag and document.chunks:
                result = await self._extract_with_rag(
                    field_name, field_spec, document, context
                )
            else:
                result = await self._extract_direct(
                    field_name, field_spec, document, context
                )
            
            result.execution_time = time.time() - start_time
            return result
            
        except Exception as e:
            logger.error(f"Field extraction failed for {field_name}: {e}")
            return FieldResult(
                field_name=field_name,
                data=None,
                confidence=0.0,
                source=f"rag_error_{document.name}",
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _extract_with_rag(
        self,
        field_name: str,
        field_spec: Any,
        document: ParsedDocument,
        context: ExtractionContext
    ) -> FieldResult:
        """Extract field using RAG approach."""
        if not self._initialized:
            await self.initialize()
        
        # Create extraction task
        task = self._create_extraction_task(field_name, field_spec, context)
        
        # Generate query embedding
        query_embedding = await self.llm_provider.embed(task.extraction_prompt)
        
        # Search for relevant chunks
        similar_chunks = await self.vector_store.search_similar(
            query_embedding=query_embedding,
            n_results=self.max_context_chunks,
            document_filter={"document_id": document.document_id}
        )
        
        # Filter by similarity threshold
        relevant_chunks = [
            (chunk, score) for chunk, score in similar_chunks
            if score >= self.similarity_threshold
        ]
        
        if not relevant_chunks:
            logger.warning(f"No relevant chunks found for field {field_name}")
            return FieldResult(
                field_name=field_name,
                data=None,
                confidence=0.0,
                source=f"rag_{document.name}",
                error="No relevant content found"
            )
        
        # Build context from relevant chunks
        context_text = self._build_context_from_chunks(relevant_chunks)
        
        # Generate extraction prompt
        extraction_prompt = self._build_extraction_prompt(
            task, context_text, field_spec
        )
        
        # Extract using LLM
        extraction_result = await self.llm_provider.generate(extraction_prompt)
        
        # Parse and validate result
        extracted_data, confidence = self._parse_extraction_result(
            extraction_result, field_spec, relevant_chunks
        )
        
        return FieldResult(
            field_name=field_name,
            data=extracted_data,
            confidence=confidence,
            source=f"rag_{document.name}",
            metadata={
                "chunks_used": len(relevant_chunks),
                "avg_similarity": sum(score for _, score in relevant_chunks) / len(relevant_chunks),
                "extraction_method": "rag"
            }
        )
    
    async def _extract_direct(
        self,
        field_name: str,
        field_spec: Any,
        document: ParsedDocument,
        context: ExtractionContext
    ) -> FieldResult:
        """Extract field using direct LLM processing."""
        # Create extraction task
        task = self._create_extraction_task(field_name, field_spec, context)
        
        # Use full document content (truncated if too long)
        max_content_length = 8000  # Adjust based on model context limits
        content = document.content
        if len(content) > max_content_length:
            content = content[:max_content_length] + "... [truncated]"
        
        # Generate extraction prompt
        extraction_prompt = self._build_extraction_prompt(
            task, content, field_spec
        )
        
        # Extract using LLM
        extraction_result = await self.llm_provider.generate(extraction_prompt)
        
        # Parse and validate result
        extracted_data, confidence = self._parse_extraction_result(
            extraction_result, field_spec, []
        )
        
        return FieldResult(
            field_name=field_name,
            data=extracted_data,
            confidence=confidence,
            source=f"direct_{document.name}",
            metadata={
                "content_length": len(content),
                "extraction_method": "direct"
            }
        )
    
    def _create_extraction_task(
        self,
        field_name: str,
        field_spec: Any,
        context: ExtractionContext
    ) -> ExtractionTask:
        """Create extraction task from field specification."""
        # Build field description
        if isinstance(field_spec, dict):
            field_description = field_spec.get("description", f"Extract {field_name}")
            field_type = field_spec.get("type", "string")
        else:
            field_description = f"Extract {field_name}"
            field_type = "string"
        
        # Build extraction prompt
        extraction_prompt = f"""
        Extract the following information from the provided text:
        
        Field: {field_name}
        Description: {field_description}
        Type: {field_type}
        Intent: {context.intent}
        Sector: {context.sector}
        
        Instructions: {context.instructions or 'Extract accurately and completely'}
        
        Please provide the extracted value in a clear, structured format.
        """
        
        return ExtractionTask(
            field_name=field_name,
            field_description=field_description,
            extraction_prompt=extraction_prompt.strip()
        )
    
    def _build_context_from_chunks(
        self,
        relevant_chunks: List[Tuple[DocumentChunk, float]]
    ) -> str:
        """Build context text from relevant chunks."""
        context_parts = []
        
        for i, (chunk, similarity) in enumerate(relevant_chunks):
            context_parts.append(
                f"--- Relevant Section {i+1} (similarity: {similarity:.2f}) ---\n"
                f"{chunk.content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_extraction_prompt(
        self,
        task: ExtractionTask,
        context_text: str,
        field_spec: Any
    ) -> str:
        """Build complete extraction prompt."""
        prompt = f"""
        {task.extraction_prompt}
        
        Context Text:
        {context_text}
        
        Please extract the requested information and respond with just the extracted value.
        If the information is not found, respond with "NOT_FOUND".
        """
        
        return prompt.strip()
    
    def _parse_extraction_result(
        self,
        extraction_result: str,
        field_spec: Any,
        relevant_chunks: List[Tuple[DocumentChunk, float]]
    ) -> Tuple[Any, float]:
        """Parse and validate extraction result."""
        result = extraction_result.strip()
        
        # Handle not found case
        if result.upper() == "NOT_FOUND" or not result:
            return None, 0.0
        
        # Calculate confidence based on various factors
        confidence = 0.8  # Base confidence
        
        # Adjust based on chunk relevance (for RAG)
        if relevant_chunks:
            avg_similarity = sum(score for _, score in relevant_chunks) / len(relevant_chunks)
            confidence *= avg_similarity
        
        # Adjust based on result length and quality
        if len(result) < 3:
            confidence *= 0.7
        elif len(result) > 100:
            confidence *= 0.9
        
        # Try to parse based on field type
        if isinstance(field_spec, dict):
            field_type = field_spec.get("type", "string")
            
            if field_type == "number":
                try:
                    result = float(result)
                    confidence *= 1.1  # Higher confidence for successful parsing
                except ValueError:
                    confidence *= 0.5
            elif field_type == "boolean":
                result = result.lower() in ["true", "yes", "1", "on"]
                confidence *= 1.1
            elif field_type == "array":
                try:
                    # Try to parse as JSON array
                    if result.startswith("[") and result.endswith("]"):
                        result = json.loads(result)
                        confidence *= 1.1
                    else:
                        # Split by common delimiters
                        result = [item.strip() for item in result.split(",")]
                except:
                    confidence *= 0.7
        
        # Ensure confidence is within bounds
        confidence = max(0.0, min(1.0, confidence))
        
        return result, confidence