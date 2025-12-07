# Unstructured Data Processing Pipeline

This document describes the unstructured data processing pipeline implementation, which handles PDF, DOCX, and text documents to extract structured information based on user intent.

## Overview

The unstructured pipeline consists of two main agents:

1. **UnstructuredAnalysisAgent** - Analyzes documents and determines extraction strategy
2. **EntityFactsExtractionAgent** - Extracts entities and facts using multiple methods

## Architecture

```
Input Documents (PDF, DOCX, TXT)
         ↓
   Document Parser
         ↓
   Document Classifier
         ↓
   Relevance Ranker
         ↓
UnstructuredAnalysisAgent
         ↓
   Extraction Strategy
         ↓
EntityFactsExtractionAgent
         ↓
   Extracted Data
```

## Components

### 1. Document Tools

#### DocumentParserTool
- **Purpose**: Extract text content from PDF, DOCX, and TXT files
- **Requirements**: 5.1
- **Features**:
  - PDF parsing using PyPDF2
  - DOCX parsing using python-docx
  - Metadata extraction (page count, author, title)
  - Table extraction from DOCX files

#### DocumentClassifierTool
- **Purpose**: Classify document structure and identify key patterns
- **Requirements**: 5.2
- **Features**:
  - Detects tables, lists, sections
  - Identifies dates, numbers, emails, URLs
  - Classifies structure type (tabular, sectioned, narrative)

#### RelevanceRankerTool
- **Purpose**: Rank documents by relevance to user intent
- **Requirements**: 5.3
- **Features**:
  - Uses vector embeddings for semantic similarity
  - Computes cosine similarity scores
  - Returns documents sorted by relevance

### 2. UnstructuredAnalysisAgent

**Requirements**: 5.1, 5.2, 5.3, 5.4, 5.5

**Responsibilities**:
1. Parse all unstructured input files
2. Classify document structures
3. Rank documents by relevance to intent
4. Determine optimal extraction strategy using LLM

**Key Methods**:

```python
async def analyze_documents(
    file_paths: List[str],
    intent: str,
    output_schema: Dict[str, Any],
    markdown_instructions: Optional[str] = None
) -> DocumentAnalysis
```

**Extraction Strategy Determination**:
- Uses LLM to analyze documents and intent
- Selects appropriate extraction methods
- Prioritizes documents for processing
- Configures method-specific parameters

### 3. EntityFactsExtractionAgent

**Requirements**: 6.1, 6.2, 6.3, 6.4, 6.5

**Responsibilities**:
1. Extract named entities using spaCy NER
2. Index documents in ChromaDB for semantic search
3. Extract field data using multiple methods with fallback
4. Support iterative refinement

**Key Methods**:

```python
async def extract(
    documents: List[Document],
    intent: str,
    output_schema: Dict[str, Any],
    strategy: ExtractionStrategy
) -> Dict[str, Any]
```

## Extraction Methods

The agent supports multiple extraction methods with automatic fallback:

### Method 1: Direct Entity Match
- **When**: Field name suggests a known entity type (person, organization, location, date)
- **How**: Matches extracted NER entities to output fields
- **Example**: Field "company_name" → matches ORG entities

### Method 2: Semantic Search
- **When**: Direct matching fails
- **How**: Uses vector similarity to find relevant document chunks
- **Process**:
  1. Generate embedding for query (intent + field name)
  2. Search ChromaDB for similar chunks
  3. Use LLM to extract value from top chunks

### Method 3: Chain-of-Thought Reasoning
- **When**: Previous methods fail or complex reasoning needed
- **How**: Uses LLM with step-by-step reasoning
- **Process**:
  1. Provide document context to LLM
  2. Ask LLM to reason about where information might be
  3. Extract value with explanation

## Usage Example

```python
from multi_agent_extractor.llm.factory import LLMProviderFactory
from multi_agent_extractor.agents import (
    UnstructuredAnalysisAgent,
    EntityFactsExtractionAgent
)

# Initialize
llm_provider = LLMProviderFactory.create_provider()
analysis_agent = UnstructuredAnalysisAgent(llm_provider)
extraction_agent = EntityFactsExtractionAgent(llm_provider)

# Step 1: Analyze documents
analysis = await analysis_agent.analyze_documents(
    file_paths=["doc1.pdf", "doc2.docx"],
    intent="Extract company information",
    output_schema={
        "company_name": "string",
        "founder": "string",
        "revenue": "string"
    }
)

# Step 2: Extract data
extracted_data = await extraction_agent.extract(
    documents=analysis.documents,
    intent="Extract company information",
    output_schema={
        "company_name": "string",
        "founder": "string",
        "revenue": "string"
    },
    strategy=analysis.strategy
)

print(extracted_data)
# Output: {"company_name": "Acme Corp", "founder": "John Smith", "revenue": "$50M"}
```

## Configuration

### spaCy Model
The agent uses spaCy for NER. Install a model:

```bash
# Small model (faster, less accurate)
python -m spacy download en_core_web_sm

# Large model (slower, more accurate)
python -m spacy download en_core_web_lg
```

Configure in agent initialization:
```python
agent = EntityFactsExtractionAgent(
    llm_provider=llm_provider,
    spacy_model="en_core_web_lg"  # or "en_core_web_sm"
)
```

### ChromaDB
Vector database for semantic search:

```python
agent = EntityFactsExtractionAgent(
    llm_provider=llm_provider,
    vector_db_path="./data/chromadb"  # Custom path
)
```

### Extraction Strategy Parameters

```python
strategy = ExtractionStrategy(
    methods=[
        ExtractionMethod.DIRECT_ENTITY_MATCH,
        ExtractionMethod.SEMANTIC_SEARCH,
        ExtractionMethod.CHAIN_OF_THOUGHT
    ],
    priority=["0", "1", "2"],  # Document indices
    parameters={
        "semantic_search_top_k": 5,  # Number of chunks to retrieve
        "fuzzy_match_threshold": 0.85,  # Similarity threshold
        "max_reasoning_iterations": 3  # Max LLM reasoning attempts
    }
)
```

## Dependencies

Required packages:
- `PyPDF2>=3.0.0` - PDF parsing
- `python-docx>=1.1.0` - DOCX parsing
- `spacy>=3.7.0` - Named entity recognition
- `chromadb>=0.4.18` - Vector database
- `google-generativeai>=0.3.0` - LLM provider (or alternatives)

## Error Handling

The pipeline includes robust error handling:

1. **Document Parsing Errors**: Logs warning and continues with other documents
2. **NER Failures**: Falls back to other extraction methods
3. **Vector DB Unavailable**: Skips semantic search method
4. **LLM Failures**: Returns None for field, logged for debugging

## Performance Considerations

1. **Document Chunking**: Large documents are split into 500-char chunks with 100-char overlap
2. **Embedding Caching**: ChromaDB caches embeddings for repeated queries
3. **Top-K Limiting**: Only processes top-ranked documents to reduce latency
4. **Parallel Processing**: Can process multiple fields concurrently

## Testing

Run the demo:
```bash
python examples/unstructured_pipeline_demo.py
```

This demonstrates:
- Document parsing and classification
- Document ranking by relevance
- Entity extraction with NER
- Multi-method field extraction

## Requirements Coverage

| Requirement | Description | Implementation |
|-------------|-------------|----------------|
| 5.1 | Analyze file types and content | DocumentParserTool |
| 5.2 | Determine extraction strategy | UnstructuredAnalysisAgent.determine_strategy() |
| 5.3 | Identify relevant documents | RelevanceRankerTool |
| 5.4 | Incorporate markdown instructions | analyze_documents() parameter |
| 5.5 | Prioritize by relevance | RelevanceRankerTool.rank_documents() |
| 6.1 | Extract named entities | EntityFactsExtractionAgent._extract_entities() |
| 6.2 | Identify relationships | _method_direct_entity_match() |
| 6.3 | Discover implicit information | _method_chain_of_thought() |
| 6.4 | Semantic search | _method_semantic_search() |
| 6.5 | Iterative refinement | Multi-method fallback in _extract_field_data() |

## Future Enhancements

1. Support for additional document formats (HTML, Markdown, RTF)
2. Image and table extraction from PDFs
3. Multi-language support with language detection
4. Custom entity types and training
5. Confidence scoring for extracted values
6. Parallel document processing
