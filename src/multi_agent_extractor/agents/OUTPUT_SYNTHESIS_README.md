# Output Synthesis & Quality Assurance Agent

## Overview

The Output Synthesis & QA Agent is responsible for merging outputs from structured and unstructured data pipelines, validating completeness, computing confidence scores, detecting PII, and implementing feedback loops for incomplete data.

**Requirements:** 7.1, 7.2, 7.3, 7.4, 7.5, 8.1, 8.2, 8.3, 9.1, 9.2, 10.1

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│           Output Synthesis & QA Agent                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │   Merger     │  │  Validator   │  │ PII Detector │    │
│  │    Tool      │  │     Tool     │  │     Tool     │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐ │
│  │           Confidence Scorer                          │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐ │
│  │         Feedback Loop Generator                      │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Key Features

### 1. Output Merging with Conflict Resolution

Merges data from multiple sources with intelligent conflict resolution:

**Priority Order:**
1. Structured data (highest reliability)
2. Unstructured data
3. Previous output data

**Conflict Resolution:**
- For scalar values: Higher priority source wins
- For lists: Merge unique values from all sources
- For disagreements: Flag with lower confidence score

### 2. Validation and Quality Assurance

**ValidatorTool** checks:
- Required field completeness
- Optional field population
- Data quality issues:
  - Empty or null values
  - Suspiciously short values
  - Placeholder values (N/A, TBD, unknown, etc.)

### 3. Confidence Scoring

Confidence scores based on source and agreement:

| Scenario | Confidence Score |
|----------|-----------------|
| Both sources agree | 0.95 |
| Structured data only | 0.90 |
| Both sources disagree | 0.85 |
| Unstructured data only | 0.70 |
| Previous output only | 0.50 |

### 4. PII Detection and Handling

**PIIDetectorTool** detects:
- Social Security Numbers (SSN)
- Phone numbers
- Email addresses
- Credit card numbers

**Handling modes:**
- **Flag mode** (`redact_pii=False`): Detect and log PII without modification
- **Redact mode** (`redact_pii=True`): Replace PII with `[REDACTED-TYPE]` tokens

### 5. Feedback Loop Mechanism

When data is incomplete:
1. Identifies missing required fields
2. Generates refinement hints for each missing field
3. Suggests alternative extraction strategies
4. Limits iterations to prevent infinite loops (default: 3)

## Usage

### Basic Usage

```python
from multi_agent_extractor.agents import OutputSynthesisQAAgent
from multi_agent_extractor.llm.factory import LLMProviderFactory

# Initialize agent
llm_provider = LLMProviderFactory.create_provider("gemini")
agent = OutputSynthesisQAAgent(
    llm_provider=llm_provider,
    redact_pii=False,  # Just flag PII, don't redact
    max_feedback_iterations=3
)

# Execute synthesis
result = await agent.execute(
    request_id="req-123",
    structured_output={"name": "John", "age": 30},
    unstructured_output={"email": "john@example.com"},
    desired_schema={"name": "string", "age": "int", "email": "string"},
    optional_schema={"phone": "string"}
)

# Access results
print(result.data)  # Merged output
print(result.confidence)  # Confidence scores per field
print(result.validation.is_complete)  # Completeness check
print(result.requires_feedback)  # Whether feedback loop needed
```

### Stateful Processing

```python
# First extraction
result1 = await agent.execute(
    request_id="req-123",
    structured_output={"name": "Alice", "age": 25},
    desired_schema={"name": "string", "age": "int", "occupation": "string"}
)

# Second extraction with previous output
result2 = await agent.execute(
    request_id="req-124",
    structured_output={"occupation": "Engineer"},
    previous_output=result1.data,  # Include previous results
    desired_schema={"name": "string", "age": "int", "occupation": "string"}
)

# result2.data now contains: {"name": "Alice", "age": 25, "occupation": "Engineer"}
```

### PII Redaction

```python
# Enable PII redaction
agent = OutputSynthesisQAAgent(
    llm_provider=llm_provider,
    redact_pii=True  # Redact PII instead of just flagging
)

result = await agent.execute(
    request_id="req-125",
    structured_output={
        "name": "Bob Smith",
        "contact": "Call 555-123-4567 or email bob@example.com",
        "ssn": "123-45-6789"
    },
    desired_schema={"name": "string", "contact": "string", "ssn": "string"}
)

# PII will be redacted:
# {
#   "name": "Bob Smith",
#   "contact": "Call [REDACTED-PHONE] or email [REDACTED-EMAIL]",
#   "ssn": "[REDACTED-SSN]"
# }
```

### Feedback Loop

```python
result = await agent.execute(
    request_id="req-126",
    structured_output={"name": "Charlie"},
    desired_schema={
        "name": "string",
        "email": "string",  # Missing
        "phone": "string"   # Missing
    },
    feedback_iteration=0
)

if result.requires_feedback:
    print("Feedback needed!")
    print(f"Missing fields: {result.feedback['missing_fields']}")
    print(f"Hints: {result.feedback['refinement_hints']}")
    print(f"Strategies: {result.feedback['search_strategies']}")
    
    # Use feedback to re-trigger extraction agents
    # with refined criteria...
```

## Tools

### ValidatorTool

Validates output completeness and quality.

**Methods:**
- `validate(data, required_schema, optional_schema)`: Validate data against schemas
- `_is_empty_value(value)`: Check if value is empty
- `_check_field_quality(field_name, value, field_spec)`: Check field quality

**Quality Checks:**
- Empty or null values
- Very short strings (< 3 characters)
- Placeholder values (N/A, unknown, TBD, etc.)

### PIIDetectorTool

Detects personally identifiable information.

**Detection Patterns:**
- SSN: `XXX-XX-XXXX`
- Phone: `XXX-XXX-XXXX` (various formats)
- Email: `user@domain.com`
- Credit Card: `XXXX-XXXX-XXXX-XXXX`

**Methods:**
- `detect(data)`: Scan data for PII
- `_scan_value(value)`: Recursively scan value
- `_scan_string(text)`: Scan string with regex patterns

## Output Format

The agent returns a `SynthesizedOutput` object:

```python
class SynthesizedOutput:
    data: Dict[str, Any]              # Merged output data
    confidence: Dict[str, float]       # Confidence per field
    validation: ValidationResult       # Validation results
    requires_feedback: bool            # Whether feedback needed
    feedback: Optional[Dict]           # Feedback for re-extraction
    sources: Dict[str, List[str]]      # Source tracking per field
```

### ValidationResult

```python
class ValidationResult:
    is_complete: bool                  # All required fields present
    missing_required_fields: List[str] # Missing required fields
    populated_optional_fields: List[str] # Populated optional fields
    quality_issues: List[str]          # Quality issues detected
```

## Configuration

Configure via constructor parameters:

```python
agent = OutputSynthesisQAAgent(
    llm_provider=llm_provider,        # LLM provider for reasoning
    redact_pii=False,                 # Flag (False) or redact (True) PII
    max_feedback_iterations=3         # Max feedback loop iterations
)
```

## Integration with Orchestrator

The Output Synthesis & QA Agent is typically called by the orchestrator after both pipelines complete:

```python
# In orchestrator
structured_result = await structured_pipeline.execute(...)
unstructured_result = await unstructured_pipeline.execute(...)

# Synthesize and validate
synthesis_result = await synthesis_agent.execute(
    request_id=request.request_id,
    structured_output=structured_result,
    unstructured_output=unstructured_result,
    previous_output=request.previous_output_data,
    desired_schema=request.desired_output_schema,
    optional_schema=request.optional_output_schema
)

# Check if feedback loop needed
if synthesis_result.requires_feedback:
    # Re-trigger extraction agents with refined criteria
    await retry_extraction_with_feedback(synthesis_result.feedback)
```

## Examples

See `examples/output_synthesis_demo.py` for comprehensive examples:

1. **Basic Synthesis**: Merging structured and unstructured outputs
2. **Conflict Resolution**: Handling disagreements between sources
3. **PII Detection**: Flagging and redacting sensitive information
4. **Validation & Feedback**: Detecting incomplete data and generating feedback
5. **Quality Checks**: Identifying quality issues
6. **Stateful Processing**: Building on previous extraction results

Run the demo:

```bash
python examples/output_synthesis_demo.py
```

## Error Handling

The agent uses the `ErrorHandler` for retry logic and includes comprehensive error handling:

- Transient errors are retried with exponential backoff
- Permanent errors fail immediately
- All errors are logged with context
- Observability through OpenTelemetry tracing

## Observability

The agent extends `ObservableAgent` and provides:

- **Structured logging**: All operations logged with request_id and agent_name
- **Distributed tracing**: OpenTelemetry spans for all operations
- **Metrics**: Execution time, success/failure rates
- **Custom operations**: Use `trace_operation()` for sub-operations

## Testing

Test the agent with various scenarios:

```python
import pytest
from multi_agent_extractor.agents import OutputSynthesisQAAgent

@pytest.mark.asyncio
async def test_basic_merge(llm_provider):
    agent = OutputSynthesisQAAgent(llm_provider)
    
    result = await agent.execute(
        request_id="test-1",
        structured_output={"name": "Test"},
        unstructured_output={"email": "test@example.com"},
        desired_schema={"name": "string", "email": "string"}
    )
    
    assert result.validation.is_complete
    assert "name" in result.data
    assert "email" in result.data
```

## Performance Considerations

- **Merging**: O(n) where n is number of fields
- **Validation**: O(n) field checks
- **PII Detection**: O(n*m) where m is number of patterns
- **Confidence Scoring**: O(n) per field

For large outputs (>1000 fields), consider:
- Parallel validation of independent fields
- Caching PII detection patterns
- Batch processing of quality checks

## Future Enhancements

1. **ML-based confidence scoring**: Learn from user feedback
2. **Custom PII patterns**: User-defined sensitive data patterns
3. **Schema evolution**: Automatic schema migration
4. **Conflict resolution strategies**: User-configurable resolution rules
5. **Quality scoring**: Numerical quality scores per field
