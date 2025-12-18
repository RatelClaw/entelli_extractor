"""
Output Validation and Quality Assurance for the Lightning Data Extractor System.

This module implements comprehensive validation logic, confidence calculation,
quality scoring, and data lineage tracking for extraction results.
"""

import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union
from pydantic import BaseModel, Field
from enum import Enum

from ..core.models import (
    ExtractionContext,
    FieldResult,
    ValidationResult
)

logger = logging.getLogger(__name__)


class ValidationRule(str, Enum):
    """Types of validation rules."""
    REQUIRED_FIELD = "required_field"
    DATA_TYPE = "data_type"
    FORMAT_VALIDATION = "format_validation"
    RANGE_VALIDATION = "range_validation"
    PATTERN_VALIDATION = "pattern_validation"
    CUSTOM_VALIDATION = "custom_validation"


class QualityMetric(str, Enum):
    """Quality metrics for assessment."""
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    VALIDITY = "validity"


class ValidationConfig(BaseModel):
    """Configuration for validation behavior."""
    strict_mode: bool = Field(default=False, description="Enable strict validation mode")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Minimum confidence threshold")
    quality_threshold: float = Field(default=0.8, ge=0.0, le=1.0, description="Minimum quality threshold")
    enable_data_lineage: bool = Field(default=True, description="Enable data lineage tracking")
    max_quality_issues: int = Field(default=10, ge=1, description="Maximum quality issues to track")
    validation_timeout: float = Field(default=5.0, ge=0.1, description="Validation timeout in seconds")


class DataLineage(BaseModel):
    """Data lineage information for a field."""
    field_name: str = Field(..., description="Name of the field")
    sources: List[str] = Field(..., description="List of data sources")
    extraction_methods: List[str] = Field(..., description="Extraction methods used")
    confidence_scores: List[float] = Field(..., description="Confidence scores from each source")
    timestamps: List[datetime] = Field(..., description="Timestamps of extractions")
    transformations: List[str] = Field(default_factory=list, description="Data transformations applied")


class QualityIssue(BaseModel):
    """Represents a quality issue found during validation."""
    field_name: str = Field(..., description="Field with the issue")
    issue_type: str = Field(..., description="Type of quality issue")
    severity: str = Field(..., description="Severity level (low, medium, high, critical)")
    description: str = Field(..., description="Description of the issue")
    suggested_fix: Optional[str] = Field(None, description="Suggested fix for the issue")
    confidence_impact: float = Field(default=0.0, description="Impact on confidence score")


class OutputValidator:
    """
    Validates extraction completeness against required schema and performs
    comprehensive quality assurance checks.
    """
    
    def __init__(self, config: ValidationConfig):
        self.config = config
        self._validation_rules: Dict[str, List[callable]] = {}
        self._quality_metrics: Dict[str, float] = {}
        self._setup_default_rules()
    
    def _setup_default_rules(self):
        """Set up default validation rules."""
        # Email validation
        self.add_validation_rule(
            "email",
            lambda value: self._validate_email(value),
            ValidationRule.PATTERN_VALIDATION
        )
        
        # Phone number validation
        self.add_validation_rule(
            "phone",
            lambda value: self._validate_phone(value),
            ValidationRule.PATTERN_VALIDATION
        )
        
        # Date validation
        self.add_validation_rule(
            "date",
            lambda value: self._validate_date(value),
            ValidationRule.FORMAT_VALIDATION
        )
        
        # Numeric range validation
        self.add_validation_rule(
            "age",
            lambda value: self._validate_age(value),
            ValidationRule.RANGE_VALIDATION
        )
    
    def add_validation_rule(
        self,
        field_pattern: str,
        validator_func: callable,
        rule_type: ValidationRule
    ):
        """Add a custom validation rule."""
        if field_pattern not in self._validation_rules:
            self._validation_rules[field_pattern] = []
        self._validation_rules[field_pattern].append(validator_func)
    
    async def validate_partial(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> ValidationResult:
        """
        Validate partial results against schema requirements.
        
        Args:
            results: Current extraction results
            context: Extraction context with schema information
            
        Returns:
            ValidationResult with completeness and quality information
        """
        required_fields = set(context.output_schema.keys())
        optional_fields = set(context.optional_schema.keys()) if context.optional_schema else set()
        
        # Check field completeness
        populated_fields = set(results.keys())
        populated_required = populated_fields & required_fields
        populated_optional = populated_fields & optional_fields
        missing_required = required_fields - populated_required
        
        # Calculate completeness score
        completeness_score = len(populated_required) / len(required_fields) if required_fields else 1.0
        
        # Perform quality checks
        quality_issues = await self._perform_quality_checks(results, context)
        
        # Calculate overall quality score
        quality_score = await self._calculate_quality_score(
            results, context, completeness_score, quality_issues
        )
        
        # Check confidence threshold
        confidence_threshold_met = await self._check_confidence_threshold(results, context)
        
        is_complete = (
            len(missing_required) == 0 and
            quality_score >= self.config.quality_threshold and
            confidence_threshold_met
        )
        
        return ValidationResult(
            is_complete=is_complete,
            quality_score=quality_score,
            missing_required_fields=list(missing_required),
            populated_optional_fields=list(populated_optional),
            quality_issues=[issue.description for issue in quality_issues[:self.config.max_quality_issues]],
            confidence_threshold_met=confidence_threshold_met
        )
    
    async def validate_complete(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> ValidationResult:
        """
        Perform complete validation including all quality checks.
        
        Args:
            results: Complete extraction results
            context: Extraction context
            
        Returns:
            Comprehensive validation result
        """
        # Start with partial validation
        validation_result = await self.validate_partial(results, context)
        
        # Additional complete validation checks
        additional_issues = await self._perform_complete_validation_checks(results, context)
        
        # Update quality issues
        all_issues = validation_result.quality_issues + [
            issue.description for issue in additional_issues
        ]
        validation_result.quality_issues = all_issues[:self.config.max_quality_issues]
        
        # Recalculate quality score with additional checks
        if additional_issues:
            penalty = min(0.2, len(additional_issues) * 0.05)
            validation_result.quality_score = max(0.0, validation_result.quality_score - penalty)
        
        return validation_result
    
    async def _perform_quality_checks(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Perform comprehensive quality checks on results."""
        quality_issues = []
        
        for field_name, value in results.items():
            # Skip None values
            if value is None:
                continue
            
            # Data type validation
            expected_type = self._get_expected_type(field_name, context)
            if expected_type and not self._validate_type(value, expected_type):
                quality_issues.append(QualityIssue(
                    field_name=field_name,
                    issue_type="type_mismatch",
                    severity="medium",
                    description=f"Field {field_name} has unexpected type {type(value).__name__}",
                    suggested_fix=f"Convert to {expected_type}",
                    confidence_impact=0.1
                ))
            
            # Pattern validation
            pattern_issues = await self._validate_field_patterns(field_name, value)
            quality_issues.extend(pattern_issues)
            
            # Content validation
            content_issues = await self._validate_field_content(field_name, value, context)
            quality_issues.extend(content_issues)
        
        return quality_issues
    
    async def _perform_complete_validation_checks(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Perform additional validation checks for complete results."""
        issues = []
        
        # Cross-field consistency checks
        consistency_issues = await self._check_cross_field_consistency(results, context)
        issues.extend(consistency_issues)
        
        # Business logic validation
        business_logic_issues = await self._validate_business_logic(results, context)
        issues.extend(business_logic_issues)
        
        # Data completeness beyond required fields
        completeness_issues = await self._check_data_completeness(results, context)
        issues.extend(completeness_issues)
        
        return issues
    
    async def _validate_field_patterns(self, field_name: str, value: Any) -> List[QualityIssue]:
        """Validate field against known patterns."""
        issues = []
        
        # Check if field matches any validation rules
        for pattern, validators in self._validation_rules.items():
            if pattern.lower() in field_name.lower():
                for validator in validators:
                    try:
                        if not validator(value):
                            issues.append(QualityIssue(
                                field_name=field_name,
                                issue_type="pattern_validation",
                                severity="medium",
                                description=f"Field {field_name} failed pattern validation",
                                confidence_impact=0.15
                            ))
                    except Exception as e:
                        logger.warning(f"Validation error for {field_name}: {e}")
        
        return issues
    
    async def _validate_field_content(
        self,
        field_name: str,
        value: Any,
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Validate field content quality."""
        issues = []
        
        # Check for empty or placeholder values
        if isinstance(value, str):
            if not value.strip():
                issues.append(QualityIssue(
                    field_name=field_name,
                    issue_type="empty_value",
                    severity="low",
                    description=f"Field {field_name} contains empty string",
                    confidence_impact=0.05
                ))
            elif value.lower() in ['n/a', 'null', 'none', 'unknown', 'tbd']:
                issues.append(QualityIssue(
                    field_name=field_name,
                    issue_type="placeholder_value",
                    severity="medium",
                    description=f"Field {field_name} contains placeholder value: {value}",
                    confidence_impact=0.1
                ))
        
        # Check for reasonable string lengths
        if isinstance(value, str) and len(value) > 1000:
            issues.append(QualityIssue(
                field_name=field_name,
                issue_type="excessive_length",
                severity="low",
                description=f"Field {field_name} has unusually long content ({len(value)} chars)",
                confidence_impact=0.05
            ))
        
        return issues
    
    async def _check_cross_field_consistency(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Check consistency between related fields."""
        issues = []
        
        # Example: Check age consistency with birth date
        if 'age' in results and 'birth_date' in results:
            try:
                age = int(results['age'])
                birth_date = results['birth_date']
                # Add logic to validate age against birth date
                # This is a placeholder for more sophisticated validation
            except (ValueError, TypeError):
                issues.append(QualityIssue(
                    field_name="age",
                    issue_type="consistency_check",
                    severity="medium",
                    description="Age and birth_date fields are inconsistent",
                    confidence_impact=0.1
                ))
        
        return issues
    
    async def _validate_business_logic(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Validate business logic rules based on sector."""
        issues = []
        
        # Sector-specific validation
        if context.sector.value == "finance":
            issues.extend(await self._validate_financial_logic(results))
        elif context.sector.value == "healthcare":
            issues.extend(await self._validate_healthcare_logic(results))
        
        return issues
    
    async def _validate_financial_logic(self, results: Dict[str, Any]) -> List[QualityIssue]:
        """Validate financial sector business logic."""
        issues = []
        
        # Example: Validate income ranges
        if 'annual_income' in results:
            try:
                income = float(results['annual_income'])
                if income < 0:
                    issues.append(QualityIssue(
                        field_name="annual_income",
                        issue_type="business_logic",
                        severity="high",
                        description="Annual income cannot be negative",
                        confidence_impact=0.2
                    ))
                elif income > 10_000_000:  # Arbitrary high threshold
                    issues.append(QualityIssue(
                        field_name="annual_income",
                        issue_type="business_logic",
                        severity="low",
                        description="Annual income seems unusually high",
                        confidence_impact=0.05
                    ))
            except (ValueError, TypeError):
                pass
        
        return issues
    
    async def _validate_healthcare_logic(self, results: Dict[str, Any]) -> List[QualityIssue]:
        """Validate healthcare sector business logic."""
        issues = []
        
        # Example: Validate age ranges for healthcare
        if 'age' in results:
            try:
                age = int(results['age'])
                if age < 0 or age > 150:
                    issues.append(QualityIssue(
                        field_name="age",
                        issue_type="business_logic",
                        severity="high",
                        description=f"Age {age} is outside valid range (0-150)",
                        confidence_impact=0.2
                    ))
            except (ValueError, TypeError):
                pass
        
        return issues
    
    async def _check_data_completeness(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> List[QualityIssue]:
        """Check overall data completeness and richness."""
        issues = []
        
        # Check if optional fields that are commonly expected are missing
        common_optional_fields = ['description', 'notes', 'metadata']
        missing_common = [
            field for field in common_optional_fields
            if field in context.optional_schema and field not in results
        ]
        
        if len(missing_common) > len(common_optional_fields) * 0.7:
            issues.append(QualityIssue(
                field_name="overall",
                issue_type="completeness",
                severity="low",
                description="Many optional fields are missing, result may lack detail",
                confidence_impact=0.05
            ))
        
        return issues
    
    async def _calculate_quality_score(
        self,
        results: Dict[str, Any],
        context: ExtractionContext,
        completeness_score: float,
        quality_issues: List[QualityIssue]
    ) -> float:
        """Calculate overall quality score."""
        # Start with completeness score
        quality_score = completeness_score
        
        # Apply penalties for quality issues
        total_penalty = sum(issue.confidence_impact for issue in quality_issues)
        quality_score = max(0.0, quality_score - total_penalty)
        
        # Bonus for populated optional fields
        if context.optional_schema:
            optional_populated = len(set(results.keys()) & set(context.optional_schema.keys()))
            optional_bonus = (optional_populated / len(context.optional_schema)) * 0.1
            quality_score = min(1.0, quality_score + optional_bonus)
        
        return quality_score
    
    async def _check_confidence_threshold(
        self,
        results: Dict[str, Any],
        context: ExtractionContext
    ) -> bool:
        """Check if confidence threshold is met."""
        # This is a placeholder - actual confidence calculation will be done
        # by ConfidenceCalculator in the same task
        return True  # Default to True for now
    
    def _get_expected_type(self, field_name: str, context: ExtractionContext) -> Optional[str]:
        """Get expected data type for a field from schema."""
        # Check in required schema
        if field_name in context.output_schema:
            schema_def = context.output_schema[field_name]
            if isinstance(schema_def, dict) and 'type' in schema_def:
                return schema_def['type']
        
        # Check in optional schema
        if context.optional_schema and field_name in context.optional_schema:
            schema_def = context.optional_schema[field_name]
            if isinstance(schema_def, dict) and 'type' in schema_def:
                return schema_def['type']
        
        return None
    
    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """Validate value against expected type."""
        type_mapping = {
            'string': str,
            'integer': int,
            'number': (int, float),
            'boolean': bool,
            'array': list,
            'object': dict
        }
        
        expected_python_type = type_mapping.get(expected_type.lower())
        if expected_python_type:
            return isinstance(value, expected_python_type)
        
        return True  # Unknown type, assume valid
    
    def _validate_email(self, value: Any) -> bool:
        """Validate email format."""
        if not isinstance(value, str):
            return False
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(email_pattern, value))
    
    def _validate_phone(self, value: Any) -> bool:
        """Validate phone number format."""
        if not isinstance(value, str):
            return False
        
        # Remove common separators
        cleaned = re.sub(r'[\s\-\(\)\+]', '', value)
        # Check if it's all digits and reasonable length
        return cleaned.isdigit() and 7 <= len(cleaned) <= 15
    
    def _validate_date(self, value: Any) -> bool:
        """Validate date format."""
        if not isinstance(value, str):
            return False
        
        # Common date patterns
        date_patterns = [
            r'^\d{4}-\d{2}-\d{2}$',  # YYYY-MM-DD
            r'^\d{2}/\d{2}/\d{4}$',  # MM/DD/YYYY
            r'^\d{2}-\d{2}-\d{4}$',  # MM-DD-YYYY
        ]
        
        return any(re.match(pattern, value) for pattern in date_patterns)
    
    def _validate_age(self, value: Any) -> bool:
        """Validate age range."""
        try:
            age = int(value)
            return 0 <= age <= 150
        except (ValueError, TypeError):
            return False


class ConfidenceCalculator:
    """
    Computes confidence scores based on source reliability and extraction methods.
    """
    
    def __init__(self, config: ValidationConfig):
        self.config = config
        self._source_reliability: Dict[str, float] = {}
        self._method_confidence: Dict[str, float] = {}
        self._setup_default_scores()
    
    def _setup_default_scores(self):
        """Set up default confidence scores for sources and methods."""
        # Source reliability scores
        self._source_reliability = {
            'structured_query': 0.9,
            'csv_extraction': 0.85,
            'json_extraction': 0.85,
            'database_query': 0.95,
            'pdf_extraction': 0.7,
            'docx_extraction': 0.75,
            'txt_extraction': 0.6,
            'rag_extraction': 0.8,
            'llm_extraction': 0.7,
            'manual_entry': 0.95
        }
        
        # Method confidence scores
        self._method_confidence = {
            'direct_match': 0.95,
            'pattern_match': 0.85,
            'semantic_search': 0.8,
            'llm_inference': 0.7,
            'statistical_inference': 0.75,
            'rule_based': 0.9
        }
    
    async def calculate(
        self,
        results: Dict[str, Any],
        context: ExtractionContext,
        field_sources: Optional[Dict[str, List[str]]] = None,
        field_history: Optional[Dict[str, List[FieldResult]]] = None
    ) -> Dict[str, float]:
        """
        Calculate confidence scores for all fields.
        
        Args:
            results: Extraction results
            context: Extraction context
            field_sources: Sources for each field
            field_history: History of field results
            
        Returns:
            Dictionary of confidence scores per field
        """
        confidence_scores = {}
        
        for field_name in results.keys():
            confidence = await self._calculate_field_confidence(
                field_name, results[field_name], context, field_sources, field_history
            )
            confidence_scores[field_name] = confidence
        
        return confidence_scores
    
    async def _calculate_field_confidence(
        self,
        field_name: str,
        value: Any,
        context: ExtractionContext,
        field_sources: Optional[Dict[str, List[str]]],
        field_history: Optional[Dict[str, List[FieldResult]]]
    ) -> float:
        """Calculate confidence for a single field."""
        
        # Base confidence from source reliability
        source_confidence = self._get_source_confidence(field_name, field_sources)
        
        # Method confidence
        method_confidence = self._get_method_confidence(field_name, field_history)
        
        # Data quality confidence
        quality_confidence = await self._assess_data_quality_confidence(field_name, value)
        
        # Consensus confidence (if multiple sources agree)
        consensus_confidence = self._get_consensus_confidence(field_name, field_history)
        
        # Combine confidences using weighted average
        weights = {
            'source': 0.3,
            'method': 0.25,
            'quality': 0.25,
            'consensus': 0.2
        }
        
        combined_confidence = (
            weights['source'] * source_confidence +
            weights['method'] * method_confidence +
            weights['quality'] * quality_confidence +
            weights['consensus'] * consensus_confidence
        )
        
        # Apply sector-specific adjustments
        sector_adjustment = self._get_sector_confidence_adjustment(context.sector.value, field_name)
        combined_confidence *= sector_adjustment
        
        return min(1.0, max(0.0, combined_confidence))
    
    def _get_source_confidence(
        self,
        field_name: str,
        field_sources: Optional[Dict[str, List[str]]]
    ) -> float:
        """Get confidence based on data sources."""
        if not field_sources or field_name not in field_sources:
            return 0.5  # Default confidence
        
        sources = field_sources[field_name]
        if not sources:
            return 0.5
        
        # Use the highest confidence source
        source_confidences = [
            self._source_reliability.get(source, 0.5) for source in sources
        ]
        
        return max(source_confidences)
    
    def _get_method_confidence(
        self,
        field_name: str,
        field_history: Optional[Dict[str, List[FieldResult]]]
    ) -> float:
        """Get confidence based on extraction methods."""
        if not field_history or field_name not in field_history:
            return 0.7  # Default method confidence
        
        results = field_history[field_name]
        if not results:
            return 0.7
        
        # Use the highest confidence from extraction methods
        # This is a simplified approach - in practice, you'd track extraction methods
        method_confidences = [result.confidence for result in results if result.confidence > 0]
        
        if method_confidences:
            return max(method_confidences)
        
        return 0.7
    
    async def _assess_data_quality_confidence(self, field_name: str, value: Any) -> float:
        """Assess confidence based on data quality indicators."""
        if value is None:
            return 0.0
        
        confidence = 0.8  # Base quality confidence
        
        # String quality checks
        if isinstance(value, str):
            # Penalize very short or very long strings
            if len(value.strip()) < 2:
                confidence *= 0.5
            elif len(value) > 500:
                confidence *= 0.9
            
            # Bonus for well-formatted data
            if self._looks_well_formatted(value):
                confidence *= 1.1
        
        # Numeric quality checks
        elif isinstance(value, (int, float)):
            # Reasonable numeric values get higher confidence
            if isinstance(value, int) and 0 <= value <= 1000000:
                confidence *= 1.05
        
        return min(1.0, confidence)
    
    def _get_consensus_confidence(
        self,
        field_name: str,
        field_history: Optional[Dict[str, List[FieldResult]]]
    ) -> float:
        """Get confidence based on consensus between multiple extractions."""
        if not field_history or field_name not in field_history:
            return 0.7  # Default consensus confidence
        
        results = field_history[field_name]
        if len(results) <= 1:
            return 0.7  # No consensus possible with single result
        
        # Check if multiple results agree
        values = [result.data for result in results if result.data is not None]
        if not values:
            return 0.3
        
        # Simple consensus: if all values are the same, high confidence
        if len(set(str(v) for v in values)) == 1:
            return 0.95  # High consensus
        
        # Partial consensus based on similarity
        unique_values = len(set(str(v) for v in values))
        consensus_ratio = 1.0 - (unique_values - 1) / len(values)
        
        return 0.5 + (consensus_ratio * 0.4)  # Scale to 0.5-0.9 range
    
    def _get_sector_confidence_adjustment(self, sector: str, field_name: str) -> float:
        """Get sector-specific confidence adjustments."""
        adjustments = {
            'finance': {
                'income': 1.1,
                'salary': 1.1,
                'revenue': 1.1,
                'default': 1.0
            },
            'healthcare': {
                'age': 1.1,
                'diagnosis': 1.05,
                'medication': 1.05,
                'default': 1.0
            },
            'general': {
                'default': 1.0
            }
        }
        
        sector_adjustments = adjustments.get(sector, adjustments['general'])
        
        # Check for field-specific adjustments
        for key, adjustment in sector_adjustments.items():
            if key != 'default' and key.lower() in field_name.lower():
                return adjustment
        
        return sector_adjustments.get('default', 1.0)
    
    def _looks_well_formatted(self, value: str) -> bool:
        """Check if string value looks well-formatted."""
        # Check for proper capitalization
        if value.istitle() or value.isupper() or value.islower():
            return True
        
        # Check for structured formats (email, phone, etc.)
        patterns = [
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',  # Email
            r'^\+?[\d\s\-\(\)]+$',  # Phone
            r'^\d{4}-\d{2}-\d{2}$',  # Date
        ]
        
        return any(re.match(pattern, value) for pattern in patterns)
    
    def set_source_reliability(self, source: str, reliability: float):
        """Set reliability score for a data source."""
        self._source_reliability[source] = max(0.0, min(1.0, reliability))
    
    def set_method_confidence(self, method: str, confidence: float):
        """Set confidence score for an extraction method."""
        self._method_confidence[method] = max(0.0, min(1.0, confidence))
    
    def get_source_reliability(self, source: str) -> float:
        """Get reliability score for a data source."""
        return self._source_reliability.get(source, 0.5)
    
    def get_method_confidence(self, method: str) -> float:
        """Get confidence score for an extraction method."""
        return self._method_confidence.get(method, 0.7)


class DataLineageTracker:
    """
    Tracks data lineage showing sources for each extracted field.
    """
    
    def __init__(self, config: ValidationConfig):
        self.config = config
        self._lineage_data: Dict[str, DataLineage] = {}
    
    def track_field_extraction(
        self,
        field_name: str,
        source: str,
        extraction_method: str,
        confidence: float,
        transformations: Optional[List[str]] = None
    ):
        """Track extraction of a field from a source."""
        if field_name not in self._lineage_data:
            self._lineage_data[field_name] = DataLineage(
                field_name=field_name,
                sources=[],
                extraction_methods=[],
                confidence_scores=[],
                timestamps=[],
                transformations=[]
            )
        
        lineage = self._lineage_data[field_name]
        lineage.sources.append(source)
        lineage.extraction_methods.append(extraction_method)
        lineage.confidence_scores.append(confidence)
        lineage.timestamps.append(datetime.utcnow())
        
        if transformations:
            lineage.transformations.extend(transformations)
    
    def get_field_lineage(self, field_name: str) -> Optional[DataLineage]:
        """Get lineage information for a specific field."""
        return self._lineage_data.get(field_name)
    
    def get_all_lineage(self) -> Dict[str, DataLineage]:
        """Get lineage information for all fields."""
        return self._lineage_data.copy()
    
    def get_lineage_summary(self) -> Dict[str, Dict[str, Any]]:
        """Get a summary of lineage information."""
        summary = {}
        
        for field_name, lineage in self._lineage_data.items():
            summary[field_name] = {
                'source_count': len(set(lineage.sources)),
                'primary_source': lineage.sources[0] if lineage.sources else None,
                'highest_confidence': max(lineage.confidence_scores) if lineage.confidence_scores else 0.0,
                'extraction_methods': list(set(lineage.extraction_methods)),
                'last_updated': max(lineage.timestamps) if lineage.timestamps else None
            }
        
        return summary
    
    def clear_lineage(self, field_name: Optional[str] = None):
        """Clear lineage data for a field or all fields."""
        if field_name:
            self._lineage_data.pop(field_name, None)
        else:
            self._lineage_data.clear()