"""
Tools for schema inference, relevance scoring, and conflict resolution.

These tools support the Schema Proposal Agent in analyzing structured data.

Requirements: 3.3, 3.4, 3.5
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np

from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class SchemaInferenceTool:
    """
    Tool for analyzing data types and distributions in structured data.
    
    Requirements: 3.3, 3.5
    """
    
    def analyze_dataframe(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze a DataFrame to extract schema information.
        
        Args:
            df: Pandas DataFrame to analyze
            
        Returns:
            Dictionary with schema information including types and statistics
        """
        schema = {}
        
        for column in df.columns:
            col_data = df[column]
            schema[column] = self.analyze_column(col_data)
        
        return schema
    
    def analyze_column(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze a single column to extract type and statistics.
        
        Args:
            series: Pandas Series to analyze
            
        Returns:
            Dictionary with column information
        """
        analysis = {
            'dtype': str(series.dtype),
            'python_type': self._infer_python_type(series),
            'null_count': int(series.isnull().sum()),
            'null_percentage': float(series.isnull().sum() / len(series) * 100),
            'unique_count': int(series.nunique()),
            'sample_values': series.dropna().head(5).tolist()
        }
        
        # Add type-specific statistics
        if pd.api.types.is_numeric_dtype(series):
            analysis.update(self._analyze_numeric(series))
        elif pd.api.types.is_string_dtype(series) or series.dtype == 'object':
            analysis.update(self._analyze_string(series))
        elif pd.api.types.is_datetime64_any_dtype(series):
            analysis.update(self._analyze_datetime(series))
        
        return analysis
    
    def _infer_python_type(self, series: pd.Series) -> str:
        """Infer Python type from Pandas Series.
        
        Args:
            series: Pandas Series
            
        Returns:
            Python type string
        """
        dtype = series.dtype
        
        if pd.api.types.is_integer_dtype(dtype):
            return 'int'
        elif pd.api.types.is_float_dtype(dtype):
            return 'float'
        elif pd.api.types.is_bool_dtype(dtype):
            return 'bool'
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            return 'datetime'
        elif pd.api.types.is_string_dtype(dtype) or dtype == 'object':
            # Try to infer more specific type from samples
            non_null = series.dropna()
            if len(non_null) == 0:
                return 'str'
            
            # Check if all values are numeric strings
            try:
                pd.to_numeric(non_null.head(100))
                return 'numeric_string'
            except (ValueError, TypeError):
                pass
            
            # Check if all values are dates
            try:
                pd.to_datetime(non_null.head(100))
                return 'date_string'
            except (ValueError, TypeError):
                pass
            
            return 'str'
        else:
            return 'unknown'
    
    def _analyze_numeric(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze numeric column.
        
        Args:
            series: Numeric Pandas Series
            
        Returns:
            Dictionary with numeric statistics
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return {
                'min': None,
                'max': None,
                'mean': None,
                'median': None,
                'std': None
            }
        
        return {
            'min': float(non_null.min()),
            'max': float(non_null.max()),
            'mean': float(non_null.mean()),
            'median': float(non_null.median()),
            'std': float(non_null.std()) if len(non_null) > 1 else 0.0
        }
    
    def _analyze_string(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze string column.
        
        Args:
            series: String Pandas Series
            
        Returns:
            Dictionary with string statistics
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return {
                'avg_length': 0,
                'min_length': 0,
                'max_length': 0,
                'most_common': []
            }
        
        lengths = non_null.astype(str).str.len()
        value_counts = non_null.value_counts().head(5)
        
        return {
            'avg_length': float(lengths.mean()),
            'min_length': int(lengths.min()),
            'max_length': int(lengths.max()),
            'most_common': [
                {'value': str(val), 'count': int(count)}
                for val, count in value_counts.items()
            ]
        }
    
    def _analyze_datetime(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze datetime column.
        
        Args:
            series: Datetime Pandas Series
            
        Returns:
            Dictionary with datetime statistics
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return {
                'min_date': None,
                'max_date': None,
                'date_range_days': None
            }
        
        min_date = non_null.min()
        max_date = non_null.max()
        
        return {
            'min_date': str(min_date),
            'max_date': str(max_date),
            'date_range_days': (max_date - min_date).days if min_date != max_date else 0
        }


class RelevanceScorerTool:
    """
    Tool for scoring field relevance using semantic similarity.
    
    Requirements: 3.3
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize the relevance scorer.
        
        Args:
            llm_provider: LLM provider for embeddings
        """
        self.llm = llm_provider
        self._embedding_cache: Dict[str, List[float]] = {}
    
    async def score_field_relevance(
        self,
        field_name: str,
        field_info: Dict[str, Any],
        intent: str,
        output_fields: List[str]
    ) -> Tuple[float, List[str]]:
        """Score how relevant a field is to the user intent and output schema.
        
        Args:
            field_name: Name of the field
            field_info: Field metadata (type, samples, etc.)
            intent: User intent description
            output_fields: List of desired output field names
            
        Returns:
            Tuple of (relevance_score, list of matching output fields)
        """
        # Get embeddings
        field_embedding = await self._get_embedding(
            f"{field_name} {field_info.get('type', '')} "
            f"{' '.join(str(v) for v in field_info.get('sample_values', [])[:3])}"
        )
        intent_embedding = await self._get_embedding(intent)
        
        # Calculate semantic similarity with intent
        intent_similarity = self._cosine_similarity(field_embedding, intent_embedding)
        
        # Calculate similarity with each output field
        output_similarities = []
        matching_fields = []
        
        for output_field in output_fields:
            output_embedding = await self._get_embedding(output_field)
            similarity = self._cosine_similarity(field_embedding, output_embedding)
            output_similarities.append(similarity)
            
            if similarity > 0.7:  # High similarity threshold
                matching_fields.append(output_field)
        
        # Combine scores
        max_output_similarity = max(output_similarities) if output_similarities else 0.0
        
        # Weighted combination: 60% output field match, 40% intent match
        relevance_score = (0.6 * max_output_similarity) + (0.4 * intent_similarity)
        
        return relevance_score, matching_fields
    
    async def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text with caching.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        if text in self._embedding_cache:
            return self._embedding_cache[text]
        
        embedding = await self.llm.embed(text)
        self._embedding_cache[text] = embedding
        
        return embedding
    
    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity score (0 to 1)
        """
        if not vec1 or not vec2:
            return 0.0
        
        # Convert to numpy arrays
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        
        # Calculate cosine similarity
        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        
        # Normalize to 0-1 range (cosine similarity is -1 to 1)
        return float((similarity + 1) / 2)


class ConflictResolverTool:
    """
    Tool for handling type mismatches and naming conflicts in schemas.
    
    Requirements: 3.4, 3.5
    """
    
    def resolve_type_conflict(
        self,
        field_name: str,
        types: List[str],
        sources: List[str]
    ) -> str:
        """Resolve type conflicts when the same field has different types.
        
        Args:
            field_name: Name of the field
            types: List of conflicting types
            sources: List of source files for each type
            
        Returns:
            Resolved type
        """
        logger.info(
            f"Resolving type conflict for field '{field_name}': {types} from {sources}"
        )
        
        # Remove duplicates while preserving order
        unique_types = []
        for t in types:
            if t not in unique_types:
                unique_types.append(t)
        
        # If only one unique type, no conflict
        if len(unique_types) == 1:
            return unique_types[0]
        
        # Type hierarchy for resolution
        type_hierarchy = {
            'null': 0,
            'bool': 1,
            'int': 2,
            'float': 3,
            'numeric_string': 4,
            'date_string': 5,
            'str': 6,
            'datetime': 7,
            'list': 8,
            'dict': 9,
            'unknown': 10
        }
        
        # Choose the most general type
        max_level = -1
        resolved_type = 'str'  # Default fallback
        
        for t in unique_types:
            level = type_hierarchy.get(t, 10)
            if level > max_level:
                max_level = level
                resolved_type = t
        
        logger.info(f"Resolved type for '{field_name}' to '{resolved_type}'")
        return resolved_type
    
    def resolve_naming_conflict(
        self,
        field_names: List[str],
        field_infos: List[Dict[str, Any]]
    ) -> str:
        """Resolve naming conflicts when similar fields have different names.
        
        Args:
            field_names: List of conflicting field names
            field_infos: List of field information dictionaries
            
        Returns:
            Resolved canonical field name
        """
        if len(field_names) == 1:
            return field_names[0]
        
        logger.info(f"Resolving naming conflict: {field_names}")
        
        # Normalize names for comparison
        normalized = [self._normalize_name(name) for name in field_names]
        
        # If all normalize to the same thing, use the most common format
        if len(set(normalized)) == 1:
            # Prefer snake_case
            snake_case = [n for n in field_names if '_' in n]
            if snake_case:
                return snake_case[0]
            
            # Prefer lowercase
            lowercase = [n for n in field_names if n.islower()]
            if lowercase:
                return lowercase[0]
            
            # Return first one
            return field_names[0]
        
        # Choose the most descriptive name (longest)
        longest = max(field_names, key=len)
        logger.info(f"Resolved naming conflict to '{longest}'")
        
        return longest
    
    def merge_field_schemas(
        self,
        field_schemas: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Merge multiple schema definitions for the same field.
        
        Args:
            field_schemas: List of schema dictionaries for the same field
            
        Returns:
            Merged schema dictionary
        """
        if len(field_schemas) == 1:
            return field_schemas[0]
        
        # Collect all types
        types = [schema.get('type', 'unknown') for schema in field_schemas]
        sources = [schema.get('source', 'unknown') for schema in field_schemas]
        
        # Resolve type conflict
        resolved_type = self.resolve_type_conflict('merged_field', types, sources)
        
        # Merge statistics
        merged_stats = {}
        for schema in field_schemas:
            stats = schema.get('stats', {})
            for key, value in stats.items():
                if key not in merged_stats:
                    merged_stats[key] = []
                merged_stats[key].append(value)
        
        # Aggregate statistics
        aggregated_stats = {}
        for key, values in merged_stats.items():
            if key in ['null_count', 'unique_count']:
                aggregated_stats[key] = sum(v for v in values if v is not None)
            elif key in ['null_percentage']:
                aggregated_stats[key] = sum(v for v in values if v is not None) / len(values)
            elif key in ['sample_values', 'most_common']:
                # Combine and deduplicate
                combined = []
                for v in values:
                    if isinstance(v, list):
                        combined.extend(v)
                aggregated_stats[key] = list(set(str(x) for x in combined))[:10]
            elif key in ['min', 'max', 'mean', 'median']:
                non_none = [v for v in values if v is not None]
                if non_none:
                    if key == 'min':
                        aggregated_stats[key] = min(non_none)
                    elif key == 'max':
                        aggregated_stats[key] = max(non_none)
                    else:
                        aggregated_stats[key] = sum(non_none) / len(non_none)
        
        return {
            'type': resolved_type,
            'sources': sources,
            'stats': aggregated_stats,
            'merged_from': len(field_schemas)
        }
    
    @staticmethod
    def _normalize_name(name: str) -> str:
        """Normalize a field name for comparison.
        
        Args:
            name: Field name
            
        Returns:
            Normalized name
        """
        # Convert to lowercase and remove special characters
        normalized = name.lower()
        normalized = normalized.replace('-', '_')
        normalized = normalized.replace(' ', '_')
        normalized = ''.join(c for c in normalized if c.isalnum() or c == '_')
        
        return normalized
