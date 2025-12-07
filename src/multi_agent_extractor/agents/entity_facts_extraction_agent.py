"""
Entity & Facts Extraction Agent.

This agent extracts named entities and facts from unstructured documents
using multiple extraction methods including NER, semantic search, and LLM reasoning.

Requirements: 6.1, 6.2, 6.3, 6.4, 6.5
"""

import logging
from typing import List, Dict, Any, Optional
import json

try:
    import spacy
    from spacy.language import Language
except ImportError:
    spacy = None
    Language = None

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None

from ..llm.provider import LLMProvider
from ..models.agent_models import (
    Document,
    Entity,
    ExtractionStrategy,
    ExtractionMethod
)
from ..observability.observable_agent import ObservableAgent

logger = logging.getLogger(__name__)


class EntityFactsExtractionAgent(ObservableAgent):
    """
    Agent for extracting entities and facts from unstructured documents.
    
    This agent uses multiple extraction methods:
    1. Named Entity Recognition (NER) using spaCy
    2. Semantic search using ChromaDB vector database
    3. Chain-of-thought reasoning using LLM
    
    Requirements: 6.1, 6.2, 6.3, 6.4, 6.5
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        spacy_model: str = "en_core_web_lg",
        vector_db_path: str = "./data/chromadb"
    ):
        """
        Initialize the Entity & Facts Extraction Agent.
        
        Args:
            llm_provider: LLM provider for reasoning and extraction
            spacy_model: Name of spaCy model to use for NER
            vector_db_path: Path to ChromaDB database
            
        Requirements: 6.1, 6.2, 6.4
        """
        super().__init__(agent_name="EntityFactsExtractionAgent")
        self.llm_provider = llm_provider
        
        # Initialize spaCy NER model (Requirement 6.1)
        if spacy is None:
            logger.warning("spaCy not installed. NER extraction will not be available.")
            self.nlp = None
        else:
            try:
                self.nlp = spacy.load(spacy_model)
                logger.info(f"Loaded spaCy model: {spacy_model}")
            except OSError:
                logger.warning(
                    f"spaCy model '{spacy_model}' not found. "
                    f"Install with: python -m spacy download {spacy_model}"
                )
                self.nlp = None
        
        # Initialize ChromaDB vector database (Requirement 6.4)
        if chromadb is None:
            logger.warning("ChromaDB not installed. Semantic search will not be available.")
            self.vector_db = None
            self.collection = None
        else:
            try:
                self.vector_db = chromadb.Client(Settings(
                    persist_directory=vector_db_path,
                    anonymized_telemetry=False
                ))
                # Collection will be created per request to avoid conflicts
                self.collection = None
                logger.info(f"Initialized ChromaDB at: {vector_db_path}")
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB: {e}")
                self.vector_db = None
                self.collection = None
    
    async def _execute(self, *args, **kwargs) -> Dict[str, Any]:
        """
        Execute the agent's core logic (required by ObservableAgent).
        
        This delegates to extract for the actual work.
        """
        return await self.extract(*args, **kwargs)
    
    async def extract(
        self,
        documents: List[Document],
        intent: str,
        output_schema: Dict[str, Any],
        strategy: ExtractionStrategy
    ) -> Dict[str, Any]:
        """
        Extract data from documents according to output schema and strategy.
        
        Args:
            documents: List of documents to extract from
            intent: User intent description
            output_schema: Desired output schema
            strategy: Extraction strategy to use
            
        Returns:
            Dictionary with extracted data matching output schema
            
        Requirements: 6.1, 6.2, 6.3, 6.4, 6.5
        """
        logger.info(f"Extracting data from {len(documents)} documents")
        
        # Index documents in vector DB for semantic search (Requirement 6.4)
        await self._index_documents(documents, intent)
        
        # Extract entities using NER (Requirement 6.1)
        all_entities = self._extract_entities(documents)
        logger.info(f"Extracted {len(all_entities)} entities using NER")
        
        # Extract data for each field in output schema
        extracted_data = {}
        for field_name, field_spec in output_schema.items():
            logger.info(f"Extracting field: {field_name}")
            
            field_data = await self._extract_field_data(
                field=field_name,
                field_spec=field_spec,
                entities=all_entities,
                documents=documents,
                intent=intent,
                strategy=strategy
            )
            
            extracted_data[field_name] = field_data
        
        return extracted_data
    
    async def _index_documents(
        self,
        documents: List[Document],
        intent: str
    ) -> None:
        """
        Index documents in vector database for semantic search.
        
        Args:
            documents: Documents to index
            intent: User intent for collection naming
            
        Requirements: 6.4
        """
        if self.vector_db is None:
            logger.warning("Vector DB not available, skipping indexing")
            return
        
        try:
            # Create or get collection for this request
            collection_name = f"docs_{hash(intent) % 10000}"
            
            # Delete existing collection if it exists
            try:
                self.vector_db.delete_collection(collection_name)
            except Exception:
                pass
            
            self.collection = self.vector_db.create_collection(
                name=collection_name,
                metadata={"intent": intent}
            )
            
            # Chunk and index documents
            doc_chunks = []
            chunk_ids = []
            chunk_metadatas = []
            
            for doc_idx, doc in enumerate(documents):
                # Split document into chunks (500 char chunks with 100 char overlap)
                chunks = self._chunk_text(doc.content, chunk_size=500, overlap=100)
                
                for chunk_idx, chunk in enumerate(chunks):
                    doc_chunks.append(chunk)
                    chunk_ids.append(f"doc{doc_idx}_chunk{chunk_idx}")
                    chunk_metadatas.append({
                        "doc_path": doc.path,
                        "doc_idx": doc_idx,
                        "chunk_idx": chunk_idx
                    })
            
            # Generate embeddings and add to collection
            if doc_chunks:
                # Get embeddings from LLM provider
                embeddings = []
                for chunk in doc_chunks:
                    embedding = await self.llm_provider.embed(chunk)
                    embeddings.append(embedding)
                
                self.collection.add(
                    documents=doc_chunks,
                    embeddings=embeddings,
                    ids=chunk_ids,
                    metadatas=chunk_metadatas
                )
                
                logger.info(f"Indexed {len(doc_chunks)} document chunks")
        
        except Exception as e:
            logger.error(f"Failed to index documents: {e}")
            self.collection = None
    
    def _chunk_text(
        self,
        text: str,
        chunk_size: int = 500,
        overlap: int = 100
    ) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks in characters
            
        Returns:
            List of text chunks
        """
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            if chunk.strip():
                chunks.append(chunk)
            
            start += (chunk_size - overlap)
        
        return chunks
    
    def _extract_entities(self, documents: List[Document]) -> List[Entity]:
        """
        Extract named entities from documents using spaCy NER.
        
        Args:
            documents: Documents to extract entities from
            
        Returns:
            List of extracted entities
            
        Requirements: 6.1
        """
        if self.nlp is None:
            logger.warning("spaCy not available, skipping NER extraction")
            return []
        
        all_entities = []
        
        for doc in documents:
            try:
                # Process document with spaCy
                spacy_doc = self.nlp(doc.content[:1000000])  # Limit to 1M chars
                
                # Extract entities
                for ent in spacy_doc.ents:
                    entity = Entity(
                        text=ent.text,
                        label=ent.label_,
                        start=ent.start_char,
                        end=ent.end_char,
                        confidence=1.0  # spaCy doesn't provide confidence scores
                    )
                    all_entities.append(entity)
            
            except Exception as e:
                logger.error(f"Failed to extract entities from {doc.path}: {e}")
                continue
        
        return all_entities
    
    async def _extract_field_data(
        self,
        field: str,
        field_spec: Any,
        entities: List[Entity],
        documents: List[Document],
        intent: str,
        strategy: ExtractionStrategy
    ) -> Any:
        """
        Extract data for a specific field using multiple methods with fallback.
        
        This implements the multi-method extraction with fallback strategy:
        1. Try direct entity matching
        2. Try semantic search
        3. Try chain-of-thought reasoning
        
        Args:
            field: Field name to extract
            field_spec: Field specification from schema
            entities: Extracted entities
            documents: Source documents
            intent: User intent
            strategy: Extraction strategy
            
        Returns:
            Extracted field value
            
        Requirements: 6.2, 6.3, 6.4, 6.5
        """
        # Try each method in the strategy order
        for method in strategy.methods:
            try:
                if method == ExtractionMethod.DIRECT_ENTITY_MATCH:
                    result = self._method_direct_entity_match(field, field_spec, entities)
                    if result is not None:
                        logger.info(f"Extracted {field} using direct entity match")
                        return result
                
                elif method == ExtractionMethod.SEMANTIC_SEARCH:
                    result = await self._method_semantic_search(
                        field, field_spec, intent, strategy.parameters
                    )
                    if result is not None:
                        logger.info(f"Extracted {field} using semantic search")
                        return result
                
                elif method == ExtractionMethod.CHAIN_OF_THOUGHT:
                    result = await self._method_chain_of_thought(
                        field, field_spec, documents, intent, strategy.parameters
                    )
                    if result is not None:
                        logger.info(f"Extracted {field} using chain-of-thought")
                        return result
            
            except Exception as e:
                logger.warning(f"Method {method} failed for field {field}: {e}")
                continue
        
        # No method succeeded
        logger.warning(f"Failed to extract field: {field}")
        return None
    
    def _method_direct_entity_match(
        self,
        field: str,
        field_spec: Any,
        entities: List[Entity]
    ) -> Optional[Any]:
        """
        Method 1: Direct entity matching from NER results.
        
        Requirements: 6.2
        """
        # Determine expected entity types based on field name
        field_lower = field.lower()
        
        entity_type_mapping = {
            'person': ['PERSON'],
            'name': ['PERSON'],
            'organization': ['ORG'],
            'company': ['ORG'],
            'location': ['GPE', 'LOC'],
            'place': ['GPE', 'LOC'],
            'date': ['DATE'],
            'time': ['TIME'],
            'money': ['MONEY'],
            'email': ['EMAIL'],
        }
        
        # Find matching entity types
        expected_types = []
        for keyword, types in entity_type_mapping.items():
            if keyword in field_lower:
                expected_types.extend(types)
        
        if not expected_types:
            return None
        
        # Find entities matching expected types
        matching_entities = [
            ent for ent in entities
            if ent.label in expected_types
        ]
        
        if not matching_entities:
            return None
        
        # Return the first matching entity (or list if multiple)
        if len(matching_entities) == 1:
            return matching_entities[0].text
        else:
            return [ent.text for ent in matching_entities[:5]]  # Limit to 5
    
    async def _method_semantic_search(
        self,
        field: str,
        field_spec: Any,
        intent: str,
        parameters: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Method 2: Semantic search using ChromaDB vector retrieval.
        
        Requirements: 6.3, 6.4
        """
        if self.collection is None:
            return None
        
        try:
            # Build search query
            query = f"{intent} {field}"
            
            # Get top_k from parameters
            top_k = parameters.get('semantic_search_top_k', 5)
            
            # Generate query embedding
            query_embedding = await self.llm_provider.embed(query)
            
            # Search vector database
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            if not results or not results['documents'] or not results['documents'][0]:
                return None
            
            # Get top results
            top_chunks = results['documents'][0]
            
            # Use LLM to extract field value from chunks
            extraction_prompt = f"""Extract the value for the field "{field}" from the following text chunks.

User Intent: {intent}

Text Chunks:
{chr(10).join(f"Chunk {i+1}: {chunk}" for i, chunk in enumerate(top_chunks))}

Extract only the specific value for "{field}". If not found, respond with "NOT_FOUND".
Respond with just the extracted value, no explanation.
"""
            
            response = await self.llm_provider.generate(
                prompt=extraction_prompt,
                temperature=0.1,
                max_tokens=200
            )
            
            response = response.strip()
            if response and response != "NOT_FOUND":
                return response
            
            return None
        
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return None
    
    async def _method_chain_of_thought(
        self,
        field: str,
        field_spec: Any,
        documents: List[Document],
        intent: str,
        parameters: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Method 3: Chain-of-thought reasoning with LLM for complex extractions.
        
        Requirements: 6.3, 6.5
        """
        try:
            # Use top 3 most relevant documents
            top_docs = documents[:3]
            
            # Build context from documents (limit size)
            context_parts = []
            for i, doc in enumerate(top_docs):
                preview = doc.content[:2000]  # Limit to 2000 chars per doc
                context_parts.append(f"Document {i+1} ({doc.path}):\n{preview}")
            
            context = "\n\n".join(context_parts)
            
            # Build chain-of-thought prompt
            prompt = f"""You are an expert at extracting information from documents using step-by-step reasoning.

USER INTENT: {intent}

FIELD TO EXTRACT: {field}

DOCUMENTS:
{context}

Use chain-of-thought reasoning to extract the value for "{field}":

1. First, identify which document(s) might contain information about "{field}"
2. Then, locate the specific section or sentence with relevant information
3. Finally, extract and format the value appropriately

Think step by step, then provide your final answer in this format:

REASONING:
[Your step-by-step reasoning here]

EXTRACTED VALUE:
[The extracted value, or "NOT_FOUND" if not present]
"""
            
            response = await self.llm_provider.generate(
                prompt=prompt,
                temperature=0.2,
                max_tokens=1000
            )
            
            # Parse response to extract the value
            if "EXTRACTED VALUE:" in response:
                value_part = response.split("EXTRACTED VALUE:")[-1].strip()
                if value_part and value_part != "NOT_FOUND":
                    return value_part
            
            return None
        
        except Exception as e:
            logger.error(f"Chain-of-thought reasoning failed: {e}")
            return None
