# Structured Data Processing Pipeline

## Overview

The Structured Data Processing Pipeline consists of two main agents that work together to analyze and extract data from CSV and JSON files:

1. **Schema Proposal Agent** - Analyzes structured files and proposes a unified schema
2. **Structured Data Extraction Agent** - Extracts data based on the proposed schema

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Schema Proposal Agent                     │
│  - Infer schemas from CSV/JSON                              │
│  - Score field relevance                                     │
│  - Resolve conflicts                                         │
│  - Propose unified schema                                    │
└────────────────────────┬────────────────────────────────────┘
                         │ ProposedSchema
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Structured Data Extraction Agent                │
│  - Load data into DuckDB                                     │
│  - Generate SQL queries                                      │
│  - Apply fuzzy matching                                      │
│  - Extract data for output fields                            │
└─────────────────────────────────────────────────────────────┘
```

## Schema Proposal Agent

### Purpose
Analyzes structured data files to understand their schemas, scores field relevance against user intent, and proposes a unified schema for extraction.

### Key Features
- **CSV Schema Inference**: Uses Pandas to analyze CSV files with comprehensive statistics
- **JSON Schema Inference**: Recursively analyzes JSON structures including nested objects
- **Semantic Relevance Scoring**: Uses LLM embeddings to score field relevance
- **Conflict Resolution**: Intelligently resolves type and naming conflicts
- **Source Mapping**: Tracks which source files contain which fields

### Usage

```python
from src.multi_agent_extractor.agents import SchemaProposalAgent
from src.multi_agent_extractor.llm.factory import LLMProviderFactory

# Initialize
llm_provider = LLMProviderFactory.create_provider()
agent = SchemaProposalAgent(llm_provider=llm_provider)

# Propose schema
proposed_schema = await agent.propose_schema(
    csv_files=["customers.csv", "orders.csv"],
    json_files=["products.json"],
    intent="Extract customer purchase information",
    output_schema={
        "customer_name": "string",
        "total_spent": "float",
        "products": "list"
    }
)

print(f"Confidence: {proposed_schema.confidence}")
print(f"Fields: {proposed_schema.fields}")
print(f"Mappings: {proposed_schema.source_mappings}")
```

### Methods

#### `propose_schema(csv_files, json_files, intent, output_schema)`
Main method that orchestrates the schema proposal process.

**Returns:** `ProposedSchema` with unified fields and source mappings

#### `_infer_csv_schema(csv_file)`
Analyzes a CSV file using Pandas to extract schema and statistics.

**Returns:** Dictionary with field types and statistics

#### `_infer_json_schema(json_file)`
Recursively analyzes JSON structure to infer schema.

**Returns:** Dictionary with field types

#### `_score_field_relevance(schemas, intent, output_schema)`
Uses LLM to score how relevant each field is to the user intent.

**Returns:** List of fields with relevance scores

#### `_unify_schemas(scored_fields)`
Merges schemas and resolves conflicts.

**Returns:** Unified schema dictionary

## Structured Data Extraction Agent

### Purpose
Extracts data from CSV and JSON files based on a proposed schema using SQL queries and fuzzy matching.

### Key Features
- **DuckDB Integration**: Efficient SQL queries on in-memory data
- **Query Generation**: Automatic SQL query generation from schema
- **Fuzzy Matching**: Entity resolution using rapidfuzz
- **Large File Optimization**: Chunked loading for files >10MB
- **Multi-source Queries**: Combines data from multiple files

### Usage

```python
from src.multi_agent_extractor.agents import StructuredDataExtractionAgent

# Initialize
agent = StructuredDataExtractionAgent(chunk_size=100000)

# Extract data
extracted_data = await agent.extract(
    proposed_schema=proposed_schema,
    csv_files=["customers.csv", "orders.csv"],
    json_files=["products.json"],
    intent="Extract customer purchase information",
    output_schema={
        "customer_name": "string",
        "total_spent": "float",
        "products": "list"
    }
)

print(extracted_data)
# {
#   "customer_name": ["John Doe", "Jane Smith", ...],
#   "total_spent": [1250.50, 890.25, ...],
#   "products": [["Product A", "Product B"], ...]
# }
```

### Methods

#### `extract(proposed_schema, csv_files, json_files, intent, output_schema)`
Main extraction method that loads data and extracts fields.

**Returns:** Dictionary with extracted data for each output field

#### `_load_csv_chunked(conn, csv_file, table_name)`
Loads large CSV files in chunks to prevent memory issues.

#### `_extract_field(conn, output_field, field_spec, proposed_schema, intent)`
Extracts data for a single output field using SQL queries.

**Returns:** Extracted data (can be single value, list, or list of dicts)

## Supporting Tools

### Schema Inference Tool

Analyzes DataFrames to extract detailed schema information.

```python
from src.multi_agent_extractor.tools import SchemaInferenceTool

tool = SchemaInferenceTool()
schema = tool.analyze_dataframe(df)
```

### Relevance Scorer Tool

Scores field relevance using semantic similarity (embeddings).

```python
from src.multi_agent_extractor.tools import RelevanceScorerTool

tool = RelevanceScorerTool(llm_provider)
score, matching_fields = await tool.score_field_relevance(
    field_name="customer_name",
    field_info={"type": "str", "sample_values": ["John", "Jane"]},
    intent="Extract customer information",
    output_fields=["name", "email"]
)
```

### Conflict Resolver Tool

Handles type mismatches and naming conflicts.

```python
from src.multi_agent_extractor.tools import ConflictResolverTool

tool = ConflictResolverTool()

# Resolve type conflict
resolved_type = tool.resolve_type_conflict(
    field_name="age",
    types=["int", "float", "str"],
    sources=["file1.csv", "file2.csv", "file3.json"]
)

# Resolve naming conflict
canonical_name = tool.resolve_naming_conflict(
    field_names=["customer_name", "customerName", "Customer_Name"],
    field_infos=[...]
)
```

### Query Generator Tool

Generates SQL queries for DuckDB.

```python
from src.multi_agent_extractor.agents.structured_data_extraction_agent import QueryGeneratorTool

tool = QueryGeneratorTool()
query = tool.generate_field_query(
    output_field="customer_name",
    source_mappings=["customers.csv:name", "orders.csv:customer"],
    intent="Extract customer names",
    conn=duckdb_connection
)
```

### Fuzzy Matcher Tool

Performs fuzzy string matching for entity resolution.

```python
from src.multi_agent_extractor.agents.structured_data_extraction_agent import FuzzyMatcherTool

tool = FuzzyMatcherTool(threshold=85)

# Deduplicate entities
unique = tool.deduplicate_entities(
    ["John Doe", "John doe", "Jane Smith", "jane smith"]
)

# Merge entity lists
merged = tool.match_and_merge(
    entities1=["Apple Inc", "Microsoft"],
    entities2=["Apple Inc.", "Google"]
)
```

## Performance Considerations

### Large Files
- Files >10MB are automatically loaded in chunks
- Default chunk size: 100,000 rows
- Configurable via `chunk_size` parameter

### Query Optimization
- Queries limited to 1000 rows by default
- DISTINCT used to avoid duplicates
- NULL values filtered out automatically

### Caching
- LLM embeddings are cached to reduce API calls
- Cache persists for the lifetime of the agent instance

### Memory Management
- DuckDB uses in-memory database for speed
- Chunked loading prevents memory overflow
- Connection closed after extraction

## Error Handling

### Graceful Degradation
- If a file fails to load, processing continues with remaining files
- If a field extraction fails, other fields are still extracted
- Fallback keyword matching if LLM scoring fails

### Logging
- Comprehensive logging at INFO and DEBUG levels
- Errors logged with full context
- Query failures include the failed query for debugging

## Integration

### With Intent Analysis Agent
The Schema Proposal Agent is called by the orchestrator as part of the structured pipeline.

### With Output Synthesis Agent
Extracted data is passed to the synthesis agent for merging with unstructured data.

### With Error Handler
Both agents support the ErrorHandler for retry logic on transient failures.

## Requirements Coverage

- **Requirement 3.1**: CSV and JSON schema analysis ✓
- **Requirement 3.2**: Unified schema proposal ✓
- **Requirement 3.3**: Field relevance scoring ✓
- **Requirement 3.4**: Conflict resolution ✓
- **Requirement 3.5**: Data profiling ✓
- **Requirement 4.1**: Schema-based extraction ✓
- **Requirement 4.2**: Query generation ✓
- **Requirement 4.3**: Fuzzy matching ✓
- **Requirement 4.4**: Large dataset optimization ✓
- **Requirement 4.5**: Output schema population ✓

## Examples

See `examples/structured_pipeline_demo.py` for a complete working example.
