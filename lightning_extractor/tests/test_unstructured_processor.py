"""
Tests for unstructured document processor and related components.
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch
from pathlib import Path
import tempfile
import os

from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, 
    UnstructuredSource, ChatSource, SourceType
)
from lightning_extractor.unstructured import (
    LightningUnstructuredProcessor, DocumentParser, ChunkingStrategy,
    RAGEngine, VectorStore, EntityExtractor, ParsedDocument, DocumentType
)
from lightning_extractor.llm.provider import LLMProvider


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing."""
    
    async def generate(self, prompt: str, model=None, **kwargs) -> str:
        return "Mock generated response"
    
    async def embed(self, text: str, model=None, **kwargs) -> list[float]:
        return [0.1, 0.2, 0.3, 0.4, 0.5]
    
    async def analyze_intent(self, text: str, context=None, **kwargs) -> dict:
        return {"intent": "test", "confidence": 0.9}
    
    def get_available_models(self) -> dict:
        return {"generation": ["mock-model"], "embedding": ["mock-embed"]}
    
    def get_model_info(self, model: str) -> dict:
        return {"name": model, "type": "mock"}
    
    @property
    def provider_name(self) -> str:
        return "mock"
    
    @property
    def is_available(self) -> bool:
        return True


@pytest.fixture
def mock_llm_provider():
    """Create mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def extraction_context():
    """Create test extraction context."""
    return ExtractionContext(
        request_id="test-123",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.GENERAL,
        output_schema={
            "name": {"type": "string", "description": "Person's name"},
            "age": {"type": "number", "description": "Person's age"}
        }
    )


@pytest.fixture
def sample_text_file():
    """Create a temporary text file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("This is a test document.\nIt contains some sample text for testing.\nJohn Doe is 30 years old.")
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    os.unlink(temp_path)


class TestDocumentParser:
    """Test document parser functionality."""
    
    def test_init(self):
        """Test parser initialization."""
        parser = DocumentParser()
        assert parser is not None
        assert hasattr(parser, '_parsers')
    
    @pytest.mark.asyncio
    async def test_parse_txt_file(self, sample_text_file, extraction_context):
        """Test parsing text file."""
        parser = DocumentParser()
        
        source = UnstructuredSource(
            source_id="test-txt",
            source_type=SourceType.TXT,
            file_path=sample_text_file
        )
        
        result = await parser.parse(source, extraction_context)
        
        assert isinstance(result, ParsedDocument)
        assert result.document_type == DocumentType.TXT
        assert "test document" in result.content
        assert result.size > 0
        assert len(result.structure.sections) > 0
    
    @pytest.mark.asyncio
    async def test_parse_chat_data(self, extraction_context):
        """Test parsing chat data."""
        entity_extractor = EntityExtractor(MockLLMProvider())
        parser = DocumentParser(entity_extractor)
        
        chat_data = [
            {"sender": "Alice", "text": "Hello there!", "timestamp": "2023-01-01T10:00:00Z"},
            {"sender": "Bob", "text": "Hi Alice, how are you?", "timestamp": "2023-01-01T10:01:00Z"}
        ]
        
        source = ChatSource(
            source_id="test-chat",
            source_type=SourceType.JSON_CHAT,
            data=chat_data
        )
        
        result = await parser.parse_chat_data(source, extraction_context)
        
        assert isinstance(result, ParsedDocument)
        assert "Alice" in result.content
        assert "Bob" in result.content
        assert len(result.structure.sections) == 2


class TestChunkingStrategy:
    """Test document chunking functionality."""
    
    @pytest.mark.asyncio
    async def test_chunk_document(self):
        """Test document chunking."""
        from lightning_extractor.unstructured.models import ProcessingStrategy
        
        chunking = ChunkingStrategy()
        
        # Create test document
        document = ParsedDocument(
            document_id="test-doc",
            name="test.txt",
            content="This is paragraph one.\n\nThis is paragraph two.\n\nThis is paragraph three.",
            size=100,
            document_type=DocumentType.TXT,
            structure=Mock()
        )
        
        strategy = ProcessingStrategy(
            use_rag=False,
            chunk_size=50,
            chunk_overlap=10,
            respect_boundaries=True
        )
        
        chunks = await chunking.chunk_document(document, strategy)
        
        assert len(chunks) > 0
        assert all(chunk.chunk_id.startswith("test-doc") for chunk in chunks)
        assert all(len(chunk.content) <= strategy.chunk_size * 2 for chunk in chunks)


class TestRAGEngine:
    """Test RAG engine functionality."""
    
    @pytest.mark.asyncio
    async def test_rag_engine_init(self, mock_llm_provider):
        """Test RAG engine initialization."""
        with patch('lightning_extractor.unstructured.rag_engine.VectorStore') as mock_vector_store:
            mock_vector_store.return_value.initialize = AsyncMock()
            
            rag_engine = RAGEngine(mock_llm_provider)
            
            assert rag_engine.llm_provider == mock_llm_provider
            assert rag_engine.similarity_threshold == 0.7
            assert rag_engine.max_context_chunks == 5
    
    @pytest.mark.asyncio
    async def test_extract_field_direct(self, mock_llm_provider, extraction_context):
        """Test direct field extraction."""
        with patch('lightning_extractor.unstructured.rag_engine.VectorStore') as mock_vector_store:
            mock_vector_store.return_value.initialize = AsyncMock()
            
            rag_engine = RAGEngine(mock_llm_provider)
            
            document = ParsedDocument(
                document_id="test-doc",
                name="test.txt",
                content="John Doe is 30 years old and works as an engineer.",
                size=50,
                document_type=DocumentType.TXT,
                structure=Mock(),
                chunks=[]
            )
            
            result = await rag_engine.extract_field(
                field_name="name",
                field_spec={"type": "string", "description": "Person's name"},
                document=document,
                context=extraction_context,
                use_rag=False
            )
            
            assert result.field_name == "name"
            assert result.confidence > 0
            assert result.source.startswith("direct_")


class TestLightningUnstructuredProcessor:
    """Test main unstructured processor."""
    
    @pytest.mark.asyncio
    async def test_processor_init(self, mock_llm_provider):
        """Test processor initialization."""
        with patch('lightning_extractor.unstructured.rag_engine.VectorStore'):
            parser = DocumentParser()
            chunking = ChunkingStrategy()
            rag_engine = RAGEngine(mock_llm_provider)
            
            processor = LightningUnstructuredProcessor(
                document_parser=parser,
                chunking_strategy=chunking,
                rag_engine=rag_engine
            )
            
            assert processor.document_parser == parser
            assert processor.chunking_strategy == chunking
            assert processor.rag_engine == rag_engine
            assert processor.size_threshold == 10_000_000
    
    def test_supports_intent(self, mock_llm_provider):
        """Test intent support check."""
        with patch('lightning_extractor.unstructured.rag_engine.VectorStore'):
            parser = DocumentParser()
            chunking = ChunkingStrategy()
            rag_engine = RAGEngine(mock_llm_provider)
            
            processor = LightningUnstructuredProcessor(
                document_parser=parser,
                chunking_strategy=chunking,
                rag_engine=rag_engine
            )
            
            # Should support all intents
            assert processor.supports_intent("persona")
            assert processor.supports_intent("knowledge_graph")
            assert processor.supports_intent("any_intent")
    
    @pytest.mark.asyncio
    async def test_process_chat_sources(self, mock_llm_provider, extraction_context):
        """Test processing chat sources."""
        with patch('lightning_extractor.unstructured.rag_engine.VectorStore'):
            entity_extractor = EntityExtractor(mock_llm_provider)
            parser = DocumentParser(entity_extractor)
            chunking = ChunkingStrategy()
            rag_engine = RAGEngine(mock_llm_provider)
            
            processor = LightningUnstructuredProcessor(
                document_parser=parser,
                chunking_strategy=chunking,
                rag_engine=rag_engine
            )
            
            chat_sources = [
                ChatSource(
                    source_id="test-chat",
                    source_type=SourceType.JSON_CHAT,
                    data=[
                        {"sender": "Alice", "text": "Hello!", "timestamp": "2023-01-01T10:00:00Z"}
                    ]
                )
            ]
            
            results = []
            async for result in processor.process_chat_sources(chat_sources, extraction_context):
                results.append(result)
            
            # Should get results for each field in output schema
            assert len(results) >= len(extraction_context.output_schema)
            assert all(hasattr(result, 'field_name') for result in results)


class TestEntityExtractor:
    """Test entity extraction functionality."""
    
    def test_entity_extractor_init(self, mock_llm_provider):
        """Test entity extractor initialization."""
        extractor = EntityExtractor(mock_llm_provider)
        
        assert extractor.llm_extractor.llm_provider == mock_llm_provider
        assert hasattr(extractor, 'regex_extractor')
        assert hasattr(extractor, 'ner_extractor')
    
    @pytest.mark.asyncio
    async def test_extract_entities_regex(self, mock_llm_provider):
        """Test regex-based entity extraction."""
        extractor = EntityExtractor(mock_llm_provider)
        
        text = "Contact John at john@example.com or call (555) 123-4567"
        
        entities = await extractor.extract_entities(
            text=text,
            use_methods=["regex"]  # Only use regex
        )
        
        # Should find email and phone
        entity_types = [e.entity_type for e in entities]
        assert "EMAIL" in entity_types
        assert "PHONE" in entity_types


if __name__ == "__main__":
    pytest.main([__file__])