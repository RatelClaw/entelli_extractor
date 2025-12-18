#!/usr/bin/env python3
"""
Demo script for the Lightning Unstructured Processor.

This script demonstrates how to use the unstructured document processor
for parsing and extracting data from various document formats.
"""

import asyncio
import tempfile
import os
from pathlib import Path

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from lightning_extractor.core.models import (
    ExtractionContext, ExtractionIntent, TargetSector, 
    UnstructuredSource, ChatSource, SourceType, PerformanceRequirements
)
from lightning_extractor.unstructured import (
    LightningUnstructuredProcessor, DocumentParser, ChunkingStrategy,
    RAGEngine, VectorStore, EntityExtractor
)


class MockLLMProvider:
    """Mock LLM provider for demo purposes."""
    
    async def generate(self, prompt: str, **kwargs) -> str:
        # Simple mock responses based on prompt content
        if "name" in prompt.lower():
            return "John Doe"
        elif "age" in prompt.lower():
            return "30"
        elif "email" in prompt.lower():
            return "john.doe@example.com"
        else:
            return "Mock extracted value"
    
    async def embed(self, text: str, **kwargs) -> list[float]:
        # Simple mock embedding based on text hash
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        return [(hash_val >> i) & 1 for i in range(128)]
    
    async def analyze_intent(self, text: str, **kwargs) -> dict:
        return {"intent": "persona", "confidence": 0.9}
    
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


async def demo_document_parsing():
    """Demonstrate document parsing capabilities."""
    print("=== Document Parsing Demo ===\n")
    
    # Create sample documents
    documents = {
        "sample.txt": "John Doe is a 30-year-old software engineer.\nHe lives in San Francisco and works at TechCorp.\nContact: john.doe@example.com, (555) 123-4567",
        "resume.md": """# John Doe - Software Engineer

## Contact Information
- Email: john.doe@example.com
- Phone: (555) 123-4567
- Location: San Francisco, CA

## Experience
- Senior Software Engineer at TechCorp (2020-Present)
- Software Developer at StartupXYZ (2018-2020)

## Skills
- Python, JavaScript, React
- Machine Learning, Data Science
- Cloud Computing (AWS, GCP)
"""
    }
    
    parser = DocumentParser()
    
    for filename, content in documents.items():
        print(f"Parsing {filename}...")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix=Path(filename).suffix, delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Determine source type
            ext = Path(filename).suffix.lower()
            source_type = {
                '.txt': SourceType.TXT,
                '.md': SourceType.MARKDOWN,
                '.pdf': SourceType.PDF,
                '.docx': SourceType.DOCX
            }.get(ext, SourceType.TXT)
            
            source = UnstructuredSource(
                source_id=f"demo-{filename}",
                source_type=source_type,
                file_path=temp_path
            )
            
            context = ExtractionContext(
                request_id="demo-123",
                intent=ExtractionIntent.PERSONA,
                sector=TargetSector.TECHNOLOGY,
                output_schema={
                    "name": {"type": "string", "description": "Person's full name"},
                    "age": {"type": "number", "description": "Person's age"},
                    "email": {"type": "string", "description": "Email address"},
                    "skills": {"type": "array", "description": "List of skills"}
                },
                performance_requirements=PerformanceRequirements()
            )
            
            result = await parser.parse(source, context)
            
            print(f"  ✓ Document: {result.name}")
            print(f"  ✓ Type: {result.document_type}")
            print(f"  ✓ Size: {result.size} bytes")
            print(f"  ✓ Sections: {len(result.structure.sections)}")
            print(f"  ✓ Content preview: {result.content[:100]}...")
            print()
            
        finally:
            os.unlink(temp_path)


async def demo_chat_data_processing():
    """Demonstrate chat data processing."""
    print("=== Chat Data Processing Demo ===\n")
    
    # Sample chat data
    chat_conversations = [
        {
            "name": "Customer Support Chat",
            "data": [
                {"sender": "Customer", "text": "Hi, I'm having trouble with my account", "timestamp": "2023-01-01T10:00:00Z"},
                {"sender": "Agent", "text": "Hello! I'd be happy to help. What's your name?", "timestamp": "2023-01-01T10:01:00Z"},
                {"sender": "Customer", "text": "My name is Sarah Johnson", "timestamp": "2023-01-01T10:02:00Z"},
                {"sender": "Agent", "text": "Thanks Sarah. Can you provide your email address?", "timestamp": "2023-01-01T10:03:00Z"},
                {"sender": "Customer", "text": "It's sarah.johnson@email.com", "timestamp": "2023-01-01T10:04:00Z"}
            ]
        },
        {
            "name": "Team Meeting Notes",
            "data": [
                {"user": "Alice", "message": "Let's discuss the Q4 roadmap", "time": "2023-01-01T14:00:00Z"},
                {"user": "Bob", "message": "We need to focus on the new AI features", "time": "2023-01-01T14:01:00Z"},
                {"user": "Charlie", "message": "I agree. The ML pipeline is ready for production", "time": "2023-01-01T14:02:00Z"}
            ]
        }
    ]
    
    # Initialize parser with entity extraction
    llm_provider = MockLLMProvider()
    entity_extractor = EntityExtractor(llm_provider)
    parser = DocumentParser(entity_extractor)
    
    for chat_info in chat_conversations:
        print(f"Processing {chat_info['name']}...")
        
        source = ChatSource(
            source_id=f"chat-{chat_info['name'].lower().replace(' ', '-')}",
            source_type=SourceType.JSON_CHAT,
            data=chat_info['data']
        )
        
        context = ExtractionContext(
            request_id="demo-chat-123",
            intent=ExtractionIntent.PERSONA,
            sector=TargetSector.GENERAL,
            output_schema={
                "participants": {"type": "array", "description": "List of chat participants"},
                "topics": {"type": "array", "description": "Main topics discussed"},
                "contact_info": {"type": "object", "description": "Any contact information mentioned"}
            },
            performance_requirements=PerformanceRequirements()
        )
        
        result = await parser.parse_chat_data(source, context)
        
        print(f"  ✓ Chat: {result.name}")
        print(f"  ✓ Messages: {len(result.structure.sections)}")
        print(f"  ✓ Content length: {len(result.content)} chars")
        print(f"  ✓ Sample content:")
        for line in result.content.split('\n')[:3]:
            print(f"    {line}")
        print()


async def demo_chunking_strategies():
    """Demonstrate different chunking strategies."""
    print("=== Document Chunking Demo ===\n")
    
    # Create a longer document for chunking
    long_content = """
    # Introduction to Machine Learning
    
    Machine learning is a subset of artificial intelligence that focuses on algorithms and statistical models.
    
    ## Supervised Learning
    
    Supervised learning uses labeled training data to learn a mapping function from inputs to outputs.
    Common algorithms include linear regression, decision trees, and neural networks.
    
    ## Unsupervised Learning
    
    Unsupervised learning finds hidden patterns in data without labeled examples.
    Clustering and dimensionality reduction are common unsupervised techniques.
    
    ## Deep Learning
    
    Deep learning uses neural networks with multiple layers to learn complex patterns.
    It has revolutionized fields like computer vision and natural language processing.
    
    ## Applications
    
    Machine learning is used in many applications:
    - Image recognition and computer vision
    - Natural language processing and chatbots
    - Recommendation systems
    - Fraud detection and cybersecurity
    - Autonomous vehicles and robotics
    
    ## Conclusion
    
    Machine learning continues to evolve and find new applications across industries.
    """
    
    from lightning_extractor.unstructured.models import ParsedDocument, DocumentStructure, ProcessingStrategy, DocumentType
    
    # Create document
    document = ParsedDocument(
        document_id="ml-guide",
        name="ml_guide.md",
        content=long_content.strip(),
        size=len(long_content),
        document_type=DocumentType.MARKDOWN,
        structure=DocumentStructure()
    )
    
    chunking = ChunkingStrategy()
    
    # Test different chunking strategies
    strategies = [
        ("Small chunks (200 chars)", ProcessingStrategy(use_rag=False, chunk_size=200, chunk_overlap=50, respect_boundaries=True)),
        ("Medium chunks (500 chars)", ProcessingStrategy(use_rag=False, chunk_size=500, chunk_overlap=100, respect_boundaries=True)),
        ("Large chunks (1000 chars)", ProcessingStrategy(use_rag=False, chunk_size=1000, chunk_overlap=200, respect_boundaries=True)),
        ("No boundaries (300 chars)", ProcessingStrategy(use_rag=False, chunk_size=300, chunk_overlap=50, respect_boundaries=False))
    ]
    
    for strategy_name, strategy in strategies:
        print(f"Testing {strategy_name}:")
        
        chunks = await chunking.chunk_document(document, strategy)
        
        print(f"  ✓ Created {len(chunks)} chunks")
        print(f"  ✓ Average chunk size: {sum(len(c.content) for c in chunks) / len(chunks):.0f} chars")
        
        # Show first chunk as example
        if chunks:
            first_chunk = chunks[0]
            print(f"  ✓ First chunk preview: {first_chunk.content[:80]}...")
        print()


async def main():
    """Run all demos."""
    print("🚀 Lightning Unstructured Processor Demo\n")
    print("This demo showcases the capabilities of the unstructured document processor.")
    print("Note: Using mock LLM provider for demonstration purposes.\n")
    
    try:
        await demo_document_parsing()
        await demo_chat_data_processing()
        await demo_chunking_strategies()
        
        print("✅ All demos completed successfully!")
        print("\nNext steps:")
        print("- Configure a real LLM provider (OpenRouter)")
        print("- Set up ChromaDB for vector storage")
        print("- Try with your own documents and chat data")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())