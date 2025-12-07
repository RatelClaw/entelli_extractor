"""
Schema Proposal Agent for analyzing and proposing unified schemas from structured data.

This agent analyzes CSV and JSON files to infer schemas, score field relevance,
and propose a unified schema for data extraction.

Requirements: 3.1, 3.2, 3.3, 3.4
"""

import logging
import json
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

import pandas as pd

from ..llm.provider import LLMProvider
from ..models.agent_models import ProposedSchema
from ..observability.observable_agent import ObservableAgent
from ..utils.error_handler import ErrorHandler

logger = logging.getLogger(__name__)


class SchemaProposalAgent(ObservableAgent):
    """
    Agent responsible for analyzing structured data files and proposing unified schemas.
    
    This agent:
    1. Infers schemas from CSV and JSON files
    2. Scores field relevance against user intent
    3. Resolves schema conflicts
    4. Proposes a unified schema for extraction
    
    Requirements: 3.1, 3.2, 3.3, 3.4
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        error_handler: Optional[ErrorHandler] = None
    ):
        """Initialize the Schema Proposal Agent.
        
        Args:
            llm_provider: LLM provider for semantic analysis
            error_handler: Error handler for retry logic
        """
        super().__init__(agent_name="schema_proposal_agent")
        self.llm = llm_provider
        self.error_handler = error_handler or ErrorHandler()
    
    async def _execute(self, *args, **kwargs) -> ProposedSchema:
        """Execute method required by ObservableAgent.
        
        Delegates to propose_schema method.
        """
        return await self.propose_schema(*args, **kwargs)
    
    async def propose_schema(
        self,
        csv_files: List[str],
        json_files: List[str],
        intent: str,
        output_schema: Dict[str, Any]
    ) -> ProposedSchema:
        """Propose a unified schema from structured data files.
        
        Args:
            csv_files: List of CSV file paths
            json_files: List of JSON file paths
            intent: User intent description
            output_schema: Desired output schema
            
        Returns:
            ProposedSchema with unified fields and source mappings
            
        Requirements: 3.1, 3.2, 3.3, 3.4
        """
        logger.info(
            f"Proposing schema for {len(csv_files)} CSV and {len(json_files)} JSON files"
        )
        
        # Infer schemas from all files
        schemas = []
        
        for csv_file in csv_files:
            try:
                schema = await self._infer_csv_schema(csv_file)
                schemas.append({
                    'file': csv_file,
                    'type': 'csv',
                    'schema': schema
                })
                logger.info(f"Inferred schema from CSV: {csv_file}")
            except Exception as e:
                logger.error(f"Failed to infer schema from CSV {csv_file}: {e}")
                # Continue with other files
        
        for json_file in json_files:
            try:
                schema = await self._infer_json_schema(json_file)
                schemas.append({
                    'file': json_file,
                    'type': 'json',
                    'schema': schema
                })
                logger.info(f"Inferred schema from JSON: {json_file}")
            except Exception as e:
                logger.error(f"Failed to infer schema from JSON {json_file}: {e}")
                # Continue with other files
        
        if not schemas:
            raise ValueError("No schemas could be inferred from provided files")
        
        # Score field relevance against intent
        scored_fields = await self._score_field_relevance(
            schemas, intent, output_schema
        )
        
        # Unify schemas and resolve conflicts
        unified_schema = self._unify_schemas(scored_fields)
        
        # Create source mappings
        source_mappings = self._create_source_mappings(schemas, unified_schema)
        
        # Calculate overall confidence
        confidence = self._calculate_confidence(scored_fields, unified_schema)
        
        proposed = ProposedSchema(
            fields=unified_schema,
            source_mappings=source_mappings,
            confidence=confidence
        )
        
        logger.info(
            f"Proposed schema with {len(unified_schema)} fields, "
            f"confidence: {confidence:.2f}"
        )
        
        return proposed
    
    async def _infer_csv_schema(self, csv_file: str) -> Dict[str, Any]:
        """Infer schema from a CSV file using Pandas.
        
        Args:
            csv_file: Path to CSV file
            
        Returns:
            Schema dictionary with field names, types, and statistics
            
        Requirements: 3.1
        """
        df = pd.read_csv(csv_file)
        
        schema = {}
        for column in df.columns:
            col_data = df[column]
            
            # Infer data type
            dtype = str(col_data.dtype)
            python_type = self._pandas_dtype_to_python_type(dtype)
            
            # Calculate statistics
            stats = {
                'null_count': int(col_data.isnull().sum()),
                'null_percentage': float(col_data.isnull().sum() / len(col_data) * 100),
                'unique_count': int(col_data.nunique()),
                'sample_values': col_data.dropna().head(5).tolist()
            }
            
            # Add numeric statistics if applicable
            if pd.api.types.is_numeric_dtype(col_data):
                stats.update({
                    'min': float(col_data.min()) if not col_data.isnull().all() else None,
                    'max': float(col_data.max()) if not col_data.isnull().all() else None,
                    'mean': float(col_data.mean()) if not col_data.isnull().all() else None,
                })
            
            schema[column] = {
                'type': python_type,
                'pandas_dtype': dtype,
                'stats': stats
            }
        
        return schema
    
    async def _infer_json_schema(self, json_file: str) -> Dict[str, Any]:
        """Infer schema from a JSON file with recursive type detection.
        
        Args:
            json_file: Path to JSON file
            
        Returns:
            Schema dictionary with field names and types
            
        Requirements: 3.2
        """
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        # Handle both single object and array of objects
        if isinstance(data, list):
            if not data:
                return {}
            # Infer from first item and merge with others
            schema = self._infer_json_object_schema(data[0])
            
            # Sample additional items to find more fields
            for item in data[1:min(len(data), 10)]:
                item_schema = self._infer_json_object_schema(item)
                schema = self._merge_json_schemas(schema, item_schema)
            
            return schema
        elif isinstance(data, dict):
            return self._infer_json_object_schema(data)
        else:
            raise ValueError(f"Unexpected JSON structure in {json_file}")
    
    def _infer_json_object_schema(
        self,
        obj: Dict[str, Any],
        prefix: str = ""
    ) -> Dict[str, Any]:
        """Recursively infer schema from a JSON object.
        
        Args:
            obj: JSON object to analyze
            prefix: Prefix for nested field names
            
        Returns:
            Schema dictionary
        """
        schema = {}
        
        for key, value in obj.items():
            field_name = f"{prefix}.{key}" if prefix else key
            
            if value is None:
                schema[field_name] = {
                    'type': 'null',
                    'nullable': True
                }
            elif isinstance(value, bool):
                schema[field_name] = {
                    'type': 'bool',
                    'nullable': False
                }
            elif isinstance(value, int):
                schema[field_name] = {
                    'type': 'int',
                    'nullable': False
                }
            elif isinstance(value, float):
                schema[field_name] = {
                    'type': 'float',
                    'nullable': False
                }
            elif isinstance(value, str):
                schema[field_name] = {
                    'type': 'str',
                    'nullable': False
                }
            elif isinstance(value, list):
                if value:
                    # Infer type from first element
                    first_elem = value[0]
                    if isinstance(first_elem, dict):
                        # Nested object array
                        nested_schema = self._infer_json_object_schema(
                            first_elem,
                            prefix=field_name
                        )
                        schema.update(nested_schema)
                    else:
                        schema[field_name] = {
                            'type': f'list[{type(first_elem).__name__}]',
                            'nullable': False
                        }
                else:
                    schema[field_name] = {
                        'type': 'list',
                        'nullable': False
                    }
            elif isinstance(value, dict):
                # Nested object
                nested_schema = self._infer_json_object_schema(value, prefix=field_name)
                schema.update(nested_schema)
            else:
                schema[field_name] = {
                    'type': 'unknown',
                    'nullable': False
                }
        
        return schema
    
    def _merge_json_schemas(
        self,
        schema1: Dict[str, Any],
        schema2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge two JSON schemas, handling type conflicts.
        
        Args:
            schema1: First schema
            schema2: Second schema
            
        Returns:
            Merged schema
        """
        merged = schema1.copy()
        
        for field, field_info in schema2.items():
            if field not in merged:
                merged[field] = field_info
            else:
                # Handle type conflicts
                if merged[field]['type'] != field_info['type']:
                    # Make nullable if types differ
                    merged[field]['nullable'] = True
                    # Use more general type
                    if 'null' in [merged[field]['type'], field_info['type']]:
                        merged[field]['type'] = (
                            merged[field]['type'] if merged[field]['type'] != 'null'
                            else field_info['type']
                        )
        
        return merged
    
    async def _score_field_relevance(
        self,
        schemas: List[Dict[str, Any]],
        intent: str,
        output_schema: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Score field relevance using LLM semantic analysis.
        
        Args:
            schemas: List of inferred schemas with file info
            intent: User intent description
            output_schema: Desired output schema
            
        Returns:
            List of fields with relevance scores
            
        Requirements: 3.3
        """
        # Collect all unique fields across schemas
        all_fields = {}
        for schema_info in schemas:
            for field_name, field_data in schema_info['schema'].items():
                if field_name not in all_fields:
                    all_fields[field_name] = {
                        'name': field_name,
                        'type': field_data.get('type'),
                        'sources': [],
                        'stats': field_data.get('stats', {})
                    }
                all_fields[field_name]['sources'].append({
                    'file': schema_info['file'],
                    'type': schema_info['type']
                })
        
        # Score each field against intent and output schema
        scored_fields = []
        
        # Create prompt for LLM
        output_fields = list(output_schema.keys())
        field_list = [
            f"- {name} ({info['type']}): samples={info['stats'].get('sample_values', [])[:3]}"
            for name, info in all_fields.items()
        ]
        
        prompt = f"""Analyze the relevance of data fields to the user's intent and desired output.

User Intent: {intent}

Desired Output Fields: {', '.join(output_fields)}

Available Data Fields:
{chr(10).join(field_list)}

For each available field, determine:
1. Which output field(s) it could populate (if any)
2. Relevance score (0.0 to 1.0)
3. Reasoning for the score

Return a JSON array with this structure:
[
  {{
    "field": "field_name",
    "output_mapping": ["output_field1", "output_field2"],
    "relevance_score": 0.85,
    "reasoning": "explanation"
  }}
]

Only include fields with relevance_score > 0.3.
"""
        
        try:
            response = await self.llm.generate(prompt, temperature=0.3)
            
            # Parse JSON response
            # Extract JSON from response (handle markdown code blocks)
            response_text = response.strip()
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()
            
            scores = json.loads(response_text)
            
            # Merge scores with field info
            for score_info in scores:
                field_name = score_info['field']
                if field_name in all_fields:
                    field_data = all_fields[field_name].copy()
                    field_data.update({
                        'output_mapping': score_info.get('output_mapping', []),
                        'relevance_score': score_info.get('relevance_score', 0.5),
                        'reasoning': score_info.get('reasoning', '')
                    })
                    scored_fields.append(field_data)
        
        except Exception as e:
            logger.warning(f"Failed to score fields with LLM: {e}. Using fallback scoring.")
            # Fallback: simple keyword matching
            for field_name, field_info in all_fields.items():
                score = self._fallback_relevance_score(
                    field_name, intent, output_fields
                )
                if score > 0.3:
                    field_data = field_info.copy()
                    field_data.update({
                        'output_mapping': [],
                        'relevance_score': score,
                        'reasoning': 'Fallback keyword matching'
                    })
                    scored_fields.append(field_data)
        
        return scored_fields
    
    def _fallback_relevance_score(
        self,
        field_name: str,
        intent: str,
        output_fields: List[str]
    ) -> float:
        """Calculate fallback relevance score using keyword matching.
        
        Args:
            field_name: Name of the field
            intent: User intent
            output_fields: List of output field names
            
        Returns:
            Relevance score between 0 and 1
        """
        field_lower = field_name.lower()
        intent_lower = intent.lower()
        
        # Check if field name appears in intent
        if field_lower in intent_lower:
            return 0.8
        
        # Check if field name matches any output field
        for output_field in output_fields:
            if field_lower == output_field.lower():
                return 0.9
            if field_lower in output_field.lower() or output_field.lower() in field_lower:
                return 0.7
        
        # Check for common keywords
        intent_words = set(intent_lower.split())
        field_words = set(field_lower.replace('_', ' ').split())
        
        overlap = intent_words.intersection(field_words)
        if overlap:
            return 0.5 + (len(overlap) * 0.1)
        
        return 0.3
    
    def _unify_schemas(
        self,
        scored_fields: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Unify schemas and resolve conflicts.
        
        Args:
            scored_fields: List of fields with relevance scores
            
        Returns:
            Unified schema dictionary
            
        Requirements: 3.4
        """
        unified = {}
        
        # Group fields by output mapping
        for field_data in scored_fields:
            field_name = field_data['name']
            output_mappings = field_data.get('output_mapping', [])
            
            # If no output mapping, use original field name
            if not output_mappings:
                output_mappings = [field_name]
            
            for output_field in output_mappings:
                if output_field not in unified:
                    unified[output_field] = {
                        'type': field_data['type'],
                        'source_fields': [field_name],
                        'relevance_score': field_data['relevance_score'],
                        'sources': field_data['sources']
                    }
                else:
                    # Resolve conflict: keep field with higher relevance
                    if field_data['relevance_score'] > unified[output_field]['relevance_score']:
                        unified[output_field]['type'] = field_data['type']
                        unified[output_field]['relevance_score'] = field_data['relevance_score']
                    
                    # Add to source fields
                    unified[output_field]['source_fields'].append(field_name)
                    unified[output_field]['sources'].extend(field_data['sources'])
        
        return unified
    
    def _create_source_mappings(
        self,
        schemas: List[Dict[str, Any]],
        unified_schema: Dict[str, Any]
    ) -> Dict[str, List[str]]:
        """Create mappings from output fields to source file fields.
        
        Args:
            schemas: Original schemas with file info
            unified_schema: Unified schema
            
        Returns:
            Dictionary mapping output fields to source field paths
        """
        mappings = {}
        
        for output_field, field_info in unified_schema.items():
            source_fields = field_info.get('source_fields', [])
            mappings[output_field] = []
            
            for source_field in source_fields:
                # Find which files contain this field
                for schema_info in schemas:
                    if source_field in schema_info['schema']:
                        mapping = f"{schema_info['file']}:{source_field}"
                        if mapping not in mappings[output_field]:
                            mappings[output_field].append(mapping)
        
        return mappings
    
    def _calculate_confidence(
        self,
        scored_fields: List[Dict[str, Any]],
        unified_schema: Dict[str, Any]
    ) -> float:
        """Calculate overall confidence in the proposed schema.
        
        Args:
            scored_fields: Scored fields
            unified_schema: Unified schema
            
        Returns:
            Confidence score between 0 and 1
        """
        if not unified_schema:
            return 0.0
        
        # Average relevance scores
        total_score = sum(
            field_info.get('relevance_score', 0.5)
            for field_info in unified_schema.values()
        )
        
        avg_score = total_score / len(unified_schema)
        
        # Penalize if we have very few fields
        if len(unified_schema) < 3:
            avg_score *= 0.8
        
        return min(avg_score, 1.0)
    
    @staticmethod
    def _pandas_dtype_to_python_type(dtype: str) -> str:
        """Convert Pandas dtype to Python type string.
        
        Args:
            dtype: Pandas dtype string
            
        Returns:
            Python type string
        """
        dtype_lower = dtype.lower()
        
        if 'int' in dtype_lower:
            return 'int'
        elif 'float' in dtype_lower:
            return 'float'
        elif 'bool' in dtype_lower:
            return 'bool'
        elif 'object' in dtype_lower or 'str' in dtype_lower:
            return 'str'
        elif 'datetime' in dtype_lower:
            return 'datetime'
        else:
            return 'str'  # Default to string
