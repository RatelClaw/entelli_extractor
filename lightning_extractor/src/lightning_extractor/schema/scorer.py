"""
Column Scorer for semantic relevance analysis.

This module provides the ColumnScorer class that scores column relevance
using semantic similarity, intent alignment, and sector-specific criteria.
"""

import asyncio
import logging
from typing import Dict, List, Optional

from ..core.models import ExtractionContext, ExtractionIntent, TargetSector
from ..llm.provider import LLMProvider
from .models import ColumnInfo, ScoredColumn, DataType

logger = logging.getLogger(__name__)


class ColumnScorer:
    """
    Scores column relevance using semantic similarity and context analysis.
    
    This class evaluates how relevant each column is for extraction based on
    user intent, target sector, and desired output schema using LLM-powered
    semantic analysis.
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the column scorer.
        
        Args:
            llm_provider: LLM provider for semantic analysis
        """
        self.llm_provider = llm_provider
        
        # Sector-specific keywords for relevance scoring
        self.sector_keywords = {
            TargetSector.FINANCE: [
                "amount", "balance", "transaction", "account", "payment", "credit", 
                "debit", "interest", "rate", "fee", "currency", "investment", "loan",
                "revenue", "profit", "loss", "asset", "liability", "equity"
            ],
            TargetSector.HEALTHCARE: [
                "patient", "diagnosis", "treatment", "medication", "doctor", "nurse",
                "hospital", "clinic", "symptom", "condition", "allergy", "vital",
                "blood", "pressure", "temperature", "weight", "height", "age"
            ],
            TargetSector.EDUCATION: [
                "student", "teacher", "course", "grade", "score", "exam", "assignment",
                "school", "university", "degree", "major", "gpa", "credit", "semester"
            ],
            TargetSector.RETAIL: [
                "product", "price", "customer", "order", "purchase", "sale", "inventory",
                "category", "brand", "sku", "quantity", "discount", "promotion", "review"
            ],
            TargetSector.TECHNOLOGY: [
                "user", "system", "application", "database", "server", "api", "log",
                "error", "performance", "metric", "version", "deployment", "config"
            ],
            TargetSector.GENERAL: []  # No specific keywords for general sector
        }
        
        # Intent-specific keywords for relevance scoring
        self.intent_keywords = {
            ExtractionIntent.PERSONA: [
                "name", "age", "gender", "location", "address", "phone", "email",
                "preference", "behavior", "interest", "demographic", "profile",
                "occupation", "income", "education", "family", "lifestyle"
            ],
            ExtractionIntent.KNOWLEDGE_GRAPH: [
                "entity", "relationship", "connection", "link", "reference", "id",
                "type", "category", "hierarchy", "parent", "child", "association"
            ],
            ExtractionIntent.FINANCIAL_ANALYSIS: [
                "amount", "value", "cost", "price", "revenue", "expense", "profit",
                "loss", "balance", "transaction", "account", "financial", "monetary"
            ],
            ExtractionIntent.DOCUMENT_RAG: [
                "content", "text", "document", "title", "description", "summary",
                "keyword", "tag", "metadata", "section", "paragraph", "sentence"
            ],
            ExtractionIntent.CUSTOM: []  # No specific keywords for custom intent
        }
    
    async def score_columns(
        self,
        columns: List[ColumnInfo],
        context: ExtractionContext,
        table_name: str
    ) -> List[ScoredColumn]:
        """
        Score columns for relevance based on context.
        
        Args:
            columns: List of columns to score
            context: Extraction context with intent and sector
            table_name: Name of the source table
            
        Returns:
            List of scored columns with relevance metrics
        """
        logger.debug(f"Scoring {len(columns)} columns for table {table_name}")
        
        # Score columns in parallel for better performance
        scoring_tasks = [
            self._score_single_column(column, context, table_name)
            for column in columns
        ]
        
        scored_columns = await asyncio.gather(*scoring_tasks)
        
        # Sort by relevance score (highest first)
        scored_columns.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return scored_columns
    
    async def _score_single_column(
        self,
        column: ColumnInfo,
        context: ExtractionContext,
        table_name: str
    ) -> ScoredColumn:
        """
        Score a single column for relevance.
        
        Args:
            column: Column to score
            context: Extraction context
            table_name: Source table name
            
        Returns:
            Scored column with relevance metrics
        """
        # Calculate different scoring components
        intent_alignment = await self._calculate_intent_alignment(column, context)
        sector_relevance = self._calculate_sector_relevance(column, context)
        output_mapping_score = await self._calculate_output_mapping_score(column, context)
        data_quality_score = self._calculate_data_quality_score(column)
        
        # Combine scores with weights
        relevance_score = (
            intent_alignment * 0.3 +
            sector_relevance * 0.25 +
            output_mapping_score * 0.3 +
            data_quality_score * 0.15
        )
        
        # Determine output field mapping
        output_mapping = await self._determine_output_mapping(column, context)
        
        # Calculate overall confidence
        confidence = self._calculate_confidence(
            intent_alignment, sector_relevance, output_mapping_score, data_quality_score
        )
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            column, intent_alignment, sector_relevance, output_mapping_score, data_quality_score
        )
        
        return ScoredColumn(
            table_name=table_name,
            column_info=column,
            relevance_score=relevance_score,
            intent_alignment=intent_alignment,
            sector_relevance=sector_relevance,
            output_mapping=output_mapping,
            confidence=confidence,
            reasoning=reasoning
        )
    
    async def _calculate_intent_alignment(
        self,
        column: ColumnInfo,
        context: ExtractionContext
    ) -> float:
        """Calculate how well column aligns with extraction intent."""
        intent_keywords = self.intent_keywords.get(context.intent, [])
        
        if not intent_keywords:
            # For custom or unknown intents, use LLM analysis
            return await self._llm_intent_alignment(column, context)
        
        # Check for keyword matches in column name
        column_name_lower = column.name.lower()
        keyword_matches = sum(1 for keyword in intent_keywords if keyword in column_name_lower)
        
        # Base score from keyword matching
        base_score = min(keyword_matches / len(intent_keywords), 1.0) if intent_keywords else 0.5
        
        # Boost score based on data type appropriateness
        type_boost = self._get_intent_type_boost(column.data_type, context.intent)
        
        # Boost score based on sample values
        sample_boost = self._analyze_sample_values_for_intent(column, context.intent)
        
        return min(1.0, base_score + type_boost + sample_boost)
    
    def _calculate_sector_relevance(
        self,
        column: ColumnInfo,
        context: ExtractionContext
    ) -> float:
        """Calculate relevance to target sector."""
        sector_keywords = self.sector_keywords.get(context.sector, [])
        
        if not sector_keywords:
            # General sector - moderate relevance for all columns
            return 0.6
        
        column_name_lower = column.name.lower()
        keyword_matches = sum(1 for keyword in sector_keywords if keyword in column_name_lower)
        
        # Base score from keyword matching
        base_score = min(keyword_matches / max(len(sector_keywords), 1), 1.0)
        
        # Boost for sector-appropriate data types
        type_boost = self._get_sector_type_boost(column.data_type, context.sector)
        
        return min(1.0, base_score + type_boost)
    
    async def _calculate_output_mapping_score(
        self,
        column: ColumnInfo,
        context: ExtractionContext
    ) -> float:
        """Calculate how well column maps to desired output schema."""
        if not context.output_schema:
            return 0.5  # Neutral score if no output schema provided
        
        best_match_score = 0.0
        
        for output_field, field_spec in context.output_schema.items():
            # Simple name similarity
            name_similarity = self._calculate_name_similarity(column.name, output_field)
            
            # Type compatibility
            type_compatibility = self._calculate_type_compatibility(
                column.data_type, field_spec
            )
            
            # Combined score for this field
            field_score = (name_similarity * 0.6 + type_compatibility * 0.4)
            best_match_score = max(best_match_score, field_score)
        
        return best_match_score
    
    def _calculate_data_quality_score(self, column: ColumnInfo) -> float:
        """Calculate data quality score for the column."""
        factors = []
        
        # Completeness (non-null ratio)
        if column.total_count > 0:
            completeness = 1.0 - (column.null_count / column.total_count)
            factors.append(completeness)
        
        # Uniqueness (for appropriate columns)
        if column.total_count > 0:
            uniqueness = min(column.unique_values / column.total_count, 1.0)
            # High uniqueness is good for IDs, bad for categories
            if column.data_type in [DataType.STRING] and "id" in column.name.lower():
                factors.append(uniqueness)
            else:
                # Moderate uniqueness is generally good
                factors.append(min(uniqueness * 2, 1.0))
        
        # Data type consistency (known type is better)
        type_quality = 1.0 if column.data_type != DataType.UNKNOWN else 0.3
        factors.append(type_quality)
        
        return sum(factors) / len(factors) if factors else 0.0
    
    async def _llm_intent_alignment(
        self,
        column: ColumnInfo,
        context: ExtractionContext
    ) -> float:
        """Use LLM to analyze intent alignment for custom intents."""
        try:
            prompt = f"""
            Analyze how relevant this database column is for the extraction intent "{context.intent.value}".
            
            Column Information:
            - Name: {column.name}
            - Data Type: {column.data_type.value}
            - Sample Values: {column.sample_values[:5]}
            - Null Count: {column.null_count}/{column.total_count}
            
            Extraction Instructions: {context.instructions or "None provided"}
            
            Rate the relevance on a scale of 0.0 to 1.0, where:
            - 0.0 = Completely irrelevant
            - 0.5 = Moderately relevant
            - 1.0 = Highly relevant
            
            Respond with only a number between 0.0 and 1.0.
            """
            
            response = await self.llm_provider.generate(prompt)
            
            # Parse the response to extract the score
            try:
                score = float(response.strip())
                return max(0.0, min(1.0, score))
            except ValueError:
                logger.warning(f"Could not parse LLM response: {response}")
                return 0.5  # Default to moderate relevance
                
        except Exception as e:
            logger.error(f"LLM intent alignment analysis failed: {e}")
            return 0.5  # Default to moderate relevance
    
    async def _determine_output_mapping(
        self,
        column: ColumnInfo,
        context: ExtractionContext
    ) -> Optional[str]:
        """Determine which output field this column should map to."""
        if not context.output_schema:
            return None
        
        best_match = None
        best_score = 0.0
        
        for output_field, field_spec in context.output_schema.items():
            # Calculate similarity score
            name_similarity = self._calculate_name_similarity(column.name, output_field)
            type_compatibility = self._calculate_type_compatibility(
                column.data_type, field_spec
            )
            
            combined_score = (name_similarity * 0.6 + type_compatibility * 0.4)
            
            if combined_score > best_score and combined_score > 0.5:  # Threshold for mapping
                best_score = combined_score
                best_match = output_field
        
        return best_match
    
    def _get_intent_type_boost(self, data_type: DataType, intent: ExtractionIntent) -> float:
        """Get boost score based on data type appropriateness for intent."""
        type_boosts = {
            ExtractionIntent.PERSONA: {
                DataType.STRING: 0.2,
                DataType.INTEGER: 0.1,
                DataType.DATE: 0.15,
                DataType.DATETIME: 0.15,
            },
            ExtractionIntent.FINANCIAL_ANALYSIS: {
                DataType.FLOAT: 0.3,
                DataType.INTEGER: 0.2,
                DataType.STRING: 0.1,
            },
            ExtractionIntent.KNOWLEDGE_GRAPH: {
                DataType.STRING: 0.2,
                DataType.INTEGER: 0.15,  # For IDs
                DataType.JSON: 0.25,
            },
        }
        
        return type_boosts.get(intent, {}).get(data_type, 0.0)
    
    def _get_sector_type_boost(self, data_type: DataType, sector: TargetSector) -> float:
        """Get boost score based on data type appropriateness for sector."""
        type_boosts = {
            TargetSector.FINANCE: {
                DataType.FLOAT: 0.2,
                DataType.INTEGER: 0.15,
                DataType.DATE: 0.1,
            },
            TargetSector.HEALTHCARE: {
                DataType.DATE: 0.2,
                DataType.DATETIME: 0.2,
                DataType.INTEGER: 0.1,
                DataType.STRING: 0.1,
            },
        }
        
        return type_boosts.get(sector, {}).get(data_type, 0.0)
    
    def _analyze_sample_values_for_intent(
        self,
        column: ColumnInfo,
        intent: ExtractionIntent
    ) -> float:
        """Analyze sample values for intent-specific patterns."""
        if not column.sample_values:
            return 0.0
        
        sample_str = " ".join(str(val).lower() for val in column.sample_values[:5])
        
        intent_patterns = {
            ExtractionIntent.PERSONA: ["name", "email", "phone", "address", "age"],
            ExtractionIntent.FINANCIAL_ANALYSIS: ["$", "usd", "amount", "balance", "total"],
            ExtractionIntent.KNOWLEDGE_GRAPH: ["id", "ref", "link", "relation"],
        }
        
        patterns = intent_patterns.get(intent, [])
        matches = sum(1 for pattern in patterns if pattern in sample_str)
        
        return min(matches * 0.1, 0.2)  # Max boost of 0.2
    
    def _calculate_name_similarity(self, column_name: str, output_field: str) -> float:
        """Calculate similarity between column name and output field name."""
        col_lower = column_name.lower()
        field_lower = output_field.lower()
        
        # Exact match
        if col_lower == field_lower:
            return 1.0
        
        # Substring match
        if col_lower in field_lower or field_lower in col_lower:
            return 0.8
        
        # Word overlap
        col_words = set(col_lower.replace('_', ' ').split())
        field_words = set(field_lower.replace('_', ' ').split())
        
        if col_words & field_words:  # Any common words
            overlap_ratio = len(col_words & field_words) / len(col_words | field_words)
            return overlap_ratio * 0.6
        
        return 0.0
    
    def _calculate_type_compatibility(self, column_type: DataType, field_spec: any) -> float:
        """Calculate type compatibility between column and output field."""
        # If field_spec is a dict with type information
        if isinstance(field_spec, dict) and "type" in field_spec:
            expected_type = field_spec["type"].lower()
            
            type_mappings = {
                "string": [DataType.STRING],
                "integer": [DataType.INTEGER],
                "float": [DataType.FLOAT, DataType.INTEGER],
                "number": [DataType.FLOAT, DataType.INTEGER],
                "boolean": [DataType.BOOLEAN],
                "date": [DataType.DATE, DataType.DATETIME],
                "datetime": [DataType.DATETIME, DataType.DATE],
                "array": [DataType.ARRAY, DataType.JSON],
                "object": [DataType.JSON],
            }
            
            compatible_types = type_mappings.get(expected_type, [])
            return 1.0 if column_type in compatible_types else 0.3
        
        # Default compatibility for unknown field specs
        return 0.5
    
    def _calculate_confidence(
        self,
        intent_alignment: float,
        sector_relevance: float,
        output_mapping_score: float,
        data_quality_score: float
    ) -> float:
        """Calculate overall confidence in the scoring."""
        # High confidence if all scores are consistent
        scores = [intent_alignment, sector_relevance, output_mapping_score, data_quality_score]
        
        # Standard deviation of scores (lower is better for confidence)
        mean_score = sum(scores) / len(scores)
        variance = sum((score - mean_score) ** 2 for score in scores) / len(scores)
        std_dev = variance ** 0.5
        
        # Confidence decreases with higher standard deviation
        consistency_factor = max(0.0, 1.0 - std_dev)
        
        # Confidence increases with higher average score
        score_factor = mean_score
        
        return (consistency_factor + score_factor) / 2.0
    
    def _generate_reasoning(
        self,
        column: ColumnInfo,
        intent_alignment: float,
        sector_relevance: float,
        output_mapping_score: float,
        data_quality_score: float
    ) -> str:
        """Generate human-readable reasoning for the score."""
        reasons = []
        
        if intent_alignment > 0.7:
            reasons.append("strongly aligns with extraction intent")
        elif intent_alignment > 0.4:
            reasons.append("moderately aligns with extraction intent")
        else:
            reasons.append("weakly aligns with extraction intent")
        
        if sector_relevance > 0.7:
            reasons.append("highly relevant to target sector")
        elif sector_relevance > 0.4:
            reasons.append("moderately relevant to target sector")
        
        if output_mapping_score > 0.7:
            reasons.append("maps well to desired output schema")
        elif output_mapping_score > 0.4:
            reasons.append("partially maps to output schema")
        
        if data_quality_score > 0.8:
            reasons.append("has high data quality")
        elif data_quality_score < 0.4:
            reasons.append("has data quality concerns")
        
        return f"Column '{column.name}' " + ", ".join(reasons) + "."