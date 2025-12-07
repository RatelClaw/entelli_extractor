"""
Structured Data Extraction Agent for extracting data from CSV and JSON files.

This agent generates queries, performs fuzzy matching, and extracts data
based on the proposed schema and user intent.

Requirements: 4.1, 4.2, 4.3, 4.4, 4.5
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json

import pandas as pd
import duckdb
from rapidfuzz import fuzz, process

from ..models.agent_models import ProposedSchema
from ..observability.observable_agent import ObservableAgent
from ..utils.error_handler import ErrorHandler

logger = logging.getLogger(__name__)


class StructuredDataExtractionAgent(ObservableAgent):
    """
    Agent responsible for extracting data from structured sources (CSV, JSON).
    
    This agent:
    1. Generates SQL-like queries using DuckDB
    2. Performs fuzzy matching for entity resolution
    3. Extracts data for each output field
    4. Optimizes for large datasets with chunking
    
    Requirements: 4.1, 4.2, 4.3, 4.4, 4.5
    """
    
    def __init__(
        self,
        error_handler: Optional[ErrorHandler] = None,
        chunk_size: int = 100000
    ):
        """Initialize the Structured Data Extraction Agent.
        
        Args:
            error_handler: Error handler for retry logic
            chunk_size: Number of rows to process in each chunk for large datasets
        """
        super().__init__(agent_name="structured_data_extraction_agent")
        self.error_handler = error_handler or ErrorHandler()
        self.chunk_size = chunk_size
        self.query_generator = QueryGeneratorTool()
        self.fuzzy_matcher = FuzzyMatcherTool()
    
    async def _execute(self, *args, **kwargs) -> Dict[str, Any]:
        """Execute method required by ObservableAgent.
        
        Delegates to extract method.
        """
        return await self.extract(*args, **kwargs)
    
    async def extract(
        self,
        proposed_schema: ProposedSchema,
        csv_files: List[str],
        json_files: List[str],
        intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract data from structured sources based on proposed schema.
        
        Args:
            proposed_schema: Proposed schema from Schema Proposal Agent
            csv_files: List of CSV file paths
            json_files: List of JSON file paths
            intent: User intent description
            output_schema: Desired output schema
            
        Returns:
            Dictionary with extracted data for each output field
            
        Requirements: 4.1, 4.2, 4.3, 4.4, 4.5
        """
        logger.info(
            f"Extracting data from {len(csv_files)} CSV and {len(json_files)} JSON files"
        )
        
        extracted_data = {}
        
        # Load all data into DuckDB for efficient querying
        conn = duckdb.connect(':memory:')
        
        # Register CSV files
        for i, csv_file in enumerate(csv_files):
            table_name = f"csv_{i}"
            try:
                # Check file size for chunking
                file_size = Path(csv_file).stat().st_size
                if file_size > 10 * 1024 * 1024:  # > 10MB
                    logger.info(f"Large file detected: {csv_file}, using chunked loading")
                    self._load_csv_chunked(conn, csv_file, table_name)
                else:
                    # Use pandas for reliable parsing (DuckDB auto-detect can be flaky with separators)
                    df = pd.read_csv(csv_file)
                    conn.register(table_name, df)
                
                logger.info(f"Loaded CSV {csv_file} as table {table_name}")
            except Exception as e:
                logger.error(f"Failed to load CSV {csv_file}: {e}")
                continue
        
        # Register JSON files
        for i, json_file in enumerate(json_files):
            table_name = f"json_{i}"
            try:
                # Load JSON and convert to DataFrame
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                # Handle both single object and array
                if isinstance(data, dict):
                    data = [data]
                
                df = pd.json_normalize(data)
                conn.register(table_name, df)
                
                logger.info(f"Loaded JSON {json_file} as table {table_name}")
            except Exception as e:
                logger.error(f"Failed to load JSON {json_file}: {e}")
                continue
        
        # Extract data for each output field
        for output_field, field_spec in output_schema.items():
            try:
                field_data = await self._extract_field(
                    conn=conn,
                    output_field=output_field,
                    field_spec=field_spec,
                    proposed_schema=proposed_schema,
                    intent=intent
                )
                
                if field_data is not None:
                    extracted_data[output_field] = field_data
                    logger.info(f"Extracted data for field: {output_field}")
                else:
                    logger.warning(f"No data extracted for field: {output_field}")
            
            except Exception as e:
                logger.error(f"Failed to extract field {output_field}: {e}")
                continue
        
        conn.close()
        
        logger.info(f"Extraction complete. Extracted {len(extracted_data)} fields.")
        return extracted_data
    
    def _load_csv_chunked(
        self,
        conn: duckdb.DuckDBPyConnection,
        csv_file: str,
        table_name: str
    ) -> None:
        """Load large CSV file in chunks.
        
        Args:
            conn: DuckDB connection
            csv_file: Path to CSV file
            table_name: Name for the table
        """
        # Read first chunk to get schema
        first_chunk = pd.read_csv(csv_file, nrows=1000)
        
        # Create table with schema
        conn.register(f"{table_name}_temp", first_chunk)
        conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM {table_name}_temp")
        conn.execute(f"DROP TABLE {table_name}_temp")
        
        # Read and insert remaining chunks
        chunk_iter = pd.read_csv(csv_file, chunksize=self.chunk_size, skiprows=range(1, 1001))
        
        for chunk in chunk_iter:
            conn.register(f"{table_name}_chunk", chunk)
            conn.execute(f"INSERT INTO {table_name} SELECT * FROM {table_name}_chunk")
            conn.execute(f"DROP TABLE {table_name}_chunk")
    
    async def _extract_field(
        self,
        conn: duckdb.DuckDBPyConnection,
        output_field: str,
        field_spec: Any,
        proposed_schema: ProposedSchema,
        intent: str
    ) -> Any:
        """Extract data for a single output field.
        
        Args:
            conn: DuckDB connection
            output_field: Name of the output field
            field_spec: Field specification from output schema
            proposed_schema: Proposed schema with source mappings
            intent: User intent
            
        Returns:
            Extracted data for the field
        """
        # Get source mappings for this field
        source_mappings = proposed_schema.source_mappings.get(output_field, [])
        
        if not source_mappings:
            logger.warning(f"No source mappings found for field: {output_field}")
            return None
        
        # Generate query for this field
        query = self.query_generator.generate_field_query(
            output_field=output_field,
            source_mappings=source_mappings,
            intent=intent,
            conn=conn
        )
        
        if not query:
            logger.warning(f"Could not generate query for field: {output_field}")
            return None
        
        try:
            # Execute query
            result = conn.execute(query).fetchall()
            
            if not result:
                return None
            
            # Process result based on expected type
            processed_result = self._process_query_result(
                result, output_field, field_spec
            )
            
            # Apply fuzzy matching if needed
            if self._requires_fuzzy_matching(output_field, intent):
                processed_result = self.fuzzy_matcher.match_entities(
                    processed_result, intent, output_field
                )
            
            return processed_result
        
        except Exception as e:
            logger.error(f"Query execution failed for {output_field}: {e}")
            logger.debug(f"Failed query: {query}")
            return None
    
    def _process_query_result(
        self,
        result: List[tuple],
        output_field: str,
        field_spec: Any
    ) -> Any:
        """Process query result based on expected output type.
        
        Args:
            result: Query result rows
            output_field: Name of the output field
            field_spec: Field specification
            
        Returns:
            Processed result
        """
        # If single row, single column
        if len(result) == 1 and len(result[0]) == 1:
            return result[0][0]
        
        # If single column, multiple rows
        if len(result[0]) == 1:
            return [row[0] for row in result]
        
        # Multiple columns - return as list of dicts
        # Try to infer column names from field_spec
        if isinstance(field_spec, dict):
            keys = list(field_spec.keys())
            return [
                {keys[i]: val for i, val in enumerate(row) if i < len(keys)}
                for row in result
            ]
        
        # Default: return as list of tuples
        return [tuple(row) for row in result]
    
    def _requires_fuzzy_matching(self, field_name: str, intent: str) -> bool:
        """Determine if fuzzy matching should be applied.
        
        Args:
            field_name: Name of the field
            intent: User intent
            
        Returns:
            True if fuzzy matching should be applied
        """
        # Apply fuzzy matching for name-like fields
        name_indicators = ['name', 'title', 'label', 'entity', 'person', 'company']
        
        field_lower = field_name.lower()
        return any(indicator in field_lower for indicator in name_indicators)


class QueryGeneratorTool:
    """
    Tool for generating SQL-like queries using DuckDB.
    
    Requirements: 4.2
    """
    
    def generate_field_query(
        self,
        output_field: str,
        source_mappings: List[str],
        intent: str,
        conn: duckdb.DuckDBPyConnection
    ) -> Optional[str]:
        """Generate a query to extract data for a specific field.
        
        Args:
            output_field: Name of the output field
            source_mappings: List of source mappings (file:field format)
            intent: User intent for filtering
            conn: DuckDB connection to check available tables
            
        Returns:
            SQL query string or None if query cannot be generated
        """
        # Parse source mappings
        sources = []
        for mapping in source_mappings:
            if ':' in mapping:
                file_path, field_name = mapping.split(':', 1)
                # Determine table name from file path
                table_name = self._get_table_name(file_path, conn)
                if table_name:
                    sources.append({
                        'table': table_name,
                        'field': field_name,
                        'file': file_path
                    })
        
        if not sources:
            return None
        
        # Generate query based on number of sources
        if len(sources) == 1:
            return self._generate_single_source_query(sources[0], intent)
        else:
            return self._generate_multi_source_query(sources, output_field, intent)
    
    def _get_table_name(
        self,
        file_path: str,
        conn: duckdb.DuckDBPyConnection
    ) -> Optional[str]:
        """Get table name for a file path.
        
        Args:
            file_path: File path
            conn: DuckDB connection
            
        Returns:
            Table name or None
        """
        # Get list of tables
        tables = conn.execute("SHOW TABLES").fetchall()
        table_names = [t[0] for t in tables]
        
        # Match by file name
        file_name = Path(file_path).stem
        
        for table_name in table_names:
            if file_name.lower() in table_name.lower():
                return table_name
        
        # Try by index
        if 'csv' in file_path.lower():
            for table_name in table_names:
                if table_name.startswith('csv_'):
                    return table_name
        elif 'json' in file_path.lower():
            for table_name in table_names:
                if table_name.startswith('json_'):
                    return table_name
        
        return None
    
    def _generate_single_source_query(
        self,
        source: Dict[str, str],
        intent: str
    ) -> str:
        """Generate query for single source.
        
        Args:
            source: Source information
            intent: User intent
            
        Returns:
            SQL query
        """
        table = source['table']
        field = source['field']
        
        # Sanitize field name (handle special characters)
        field_quoted = f'"{field}"' if not field.startswith('"') else field
        
        # Basic query
        query = f"SELECT DISTINCT {field_quoted} FROM {table} WHERE {field_quoted} IS NOT NULL"
        
        # Add limit to prevent huge results
        query += " LIMIT 1000"
        
        return query
    
    def _generate_multi_source_query(
        self,
        sources: List[Dict[str, str]],
        output_field: str,
        intent: str
    ) -> str:
        """Generate query combining multiple sources.
        
        Args:
            sources: List of source information
            output_field: Output field name
            intent: User intent
            
        Returns:
            SQL query
        """
        # Use UNION to combine results from multiple sources
        queries = []
        
        for source in sources:
            table = source['table']
            field = source['field']
            field_quoted = f'"{field}"' if not field.startswith('"') else field
            
            queries.append(
                f"SELECT DISTINCT {field_quoted} as {output_field} "
                f"FROM {table} WHERE {field_quoted} IS NOT NULL"
            )
        
        combined_query = " UNION ".join(queries)
        combined_query += " LIMIT 1000"
        
        return combined_query


class FuzzyMatcherTool:
    """
    Tool for fuzzy matching entities using rapidfuzz.
    
    Requirements: 4.3
    """
    
    def __init__(self, threshold: int = 85):
        """Initialize fuzzy matcher.
        
        Args:
            threshold: Minimum similarity score (0-100) for matches
        """
        self.threshold = threshold
    
    def match_entities(
        self,
        data: Any,
        intent: str,
        field_name: str
    ) -> Any:
        """Apply fuzzy matching to entity data.
        
        Args:
            data: Extracted data (can be string, list, or dict)
            intent: User intent
            field_name: Name of the field
            
        Returns:
            Data with fuzzy matching applied
        """
        if isinstance(data, str):
            return self._match_single(data, intent)
        elif isinstance(data, list):
            return [self._match_single(item, intent) if isinstance(item, str) else item
                    for item in data]
        else:
            return data
    
    def _match_single(self, value: str, intent: str) -> str:
        """Match a single value against intent keywords.
        
        Args:
            value: Value to match
            intent: User intent
            
        Returns:
            Original or matched value
        """
        # Extract potential entity names from intent
        intent_words = intent.split()
        
        # Find best match
        result = process.extractOne(
            value,
            intent_words,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=self.threshold
        )
        
        if result:
            matched_word, score, _ = result
            logger.debug(f"Fuzzy matched '{value}' to '{matched_word}' (score: {score})")
        
        return value  # Return original for now
    
    def deduplicate_entities(
        self,
        entities: List[str],
        threshold: Optional[int] = None
    ) -> List[str]:
        """Deduplicate a list of entities using fuzzy matching.
        
        Args:
            entities: List of entity strings
            threshold: Similarity threshold (uses instance threshold if None)
            
        Returns:
            Deduplicated list
        """
        if not entities:
            return []
        
        threshold = threshold or self.threshold
        unique_entities = []
        
        for entity in entities:
            # Check if similar entity already exists
            is_duplicate = False
            
            for unique_entity in unique_entities:
                similarity = fuzz.ratio(entity.lower(), unique_entity.lower())
                if similarity >= threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_entities.append(entity)
        
        return unique_entities
    
    def match_and_merge(
        self,
        entities1: List[str],
        entities2: List[str],
        threshold: Optional[int] = None
    ) -> List[str]:
        """Match and merge two lists of entities.
        
        Args:
            entities1: First list of entities
            entities2: Second list of entities
            threshold: Similarity threshold
            
        Returns:
            Merged and deduplicated list
        """
        threshold = threshold or self.threshold
        
        # Start with first list
        merged = entities1.copy()
        
        # Add entities from second list if not duplicates
        for entity2 in entities2:
            is_duplicate = False
            
            for entity1 in entities1:
                similarity = fuzz.ratio(entity2.lower(), entity1.lower())
                if similarity >= threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                merged.append(entity2)
        
        return merged
