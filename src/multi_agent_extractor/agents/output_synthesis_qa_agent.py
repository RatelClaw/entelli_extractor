"""
Output Synthesis & Quality Assurance Agent.

This agent merges outputs from structured and unstructured pipelines,
validates completeness, computes confidence scores, detects PII, and
implements a feedback loop for incomplete data.

Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 8.1, 8.2, 8.3, 9.1, 9.2, 10.1
"""

import re
from typing import Dict, List, Any, Optional, Set, Tuple
from collections import defaultdict

from ..llm.provider import LLMProvider
from ..models.agent_models import (
    ValidationResult,
    SynthesizedOutput,
    ExtractionMethod,
)
from ..observability.observable_agent import ObservableAgent
from ..utils.error_handler import ErrorHandler


class ValidatorTool:
    """Tool for validating output completeness against required schema."""
    
    def __init__(self):
        """Initialize the validator tool."""
        pass
    
    def validate(
        self,
        data: Dict[str, Any],
        required_schema: Dict[str, Any],
        optional_schema: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate data against required and optional schemas.
        
        Args:
            data: Extracted data to validate
            required_schema: Required output schema
            optional_schema: Optional output schema
            
        Returns:
            ValidationResult with completeness and quality information
        """
        missing_required = []
        populated_optional = []
        quality_issues = []
        
        # Check required fields
        for field_name, field_spec in required_schema.items():
            if field_name not in data or data[field_name] is None:
                missing_required.append(field_name)
            elif self._is_empty_value(data[field_name]):
                missing_required.append(field_name)
                quality_issues.append(f"Field '{field_name}' is empty")
            else:
                # Check data quality
                issues = self._check_field_quality(field_name, data[field_name], field_spec)
                quality_issues.extend(issues)
        
        # Check optional fields
        for field_name in optional_schema.keys():
            if field_name in data and data[field_name] is not None:
                if not self._is_empty_value(data[field_name]):
                    populated_optional.append(field_name)
        
        is_complete = len(missing_required) == 0
        
        return ValidationResult(
            is_complete=is_complete,
            missing_required_fields=missing_required,
            populated_optional_fields=populated_optional,
            quality_issues=quality_issues
        )
    
    def _is_empty_value(self, value: Any) -> bool:
        """Check if a value is considered empty."""
        if value is None:
            return True
        if isinstance(value, str) and not value.strip():
            return True
        if isinstance(value, (list, dict)) and len(value) == 0:
            return True
        return False
    
    def _check_field_quality(
        self,
        field_name: str,
        value: Any,
        field_spec: Any
    ) -> List[str]:
        """
        Check quality of a field value.
        
        Args:
            field_name: Name of the field
            value: Field value
            field_spec: Field specification from schema
            
        Returns:
            List of quality issues found
        """
        issues = []
        
        # Check for very short strings that might be incomplete
        if isinstance(value, str) and len(value) < 3:
            issues.append(f"Field '{field_name}' has suspiciously short value: '{value}'")
        
        # Check for placeholder values
        placeholder_patterns = [
            r'^n/?a$',
            r'^unknown$',
            r'^none$',
            r'^null$',
            r'^todo$',
            r'^tbd$',
        ]
        if isinstance(value, str):
            for pattern in placeholder_patterns:
                if re.match(pattern, value.strip().lower()):
                    issues.append(f"Field '{field_name}' contains placeholder value: '{value}'")
                    break
        
        return issues


class PIIDetectorTool:
    """Tool for detecting personally identifiable information (PII)."""
    
    # PII detection patterns
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    PHONE_PATTERN = re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b')
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    CREDIT_CARD_PATTERN = re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b')
    
    # Common PII entity labels from NER
    PII_ENTITY_LABELS = {'PERSON', 'EMAIL', 'PHONE', 'SSN', 'CREDIT_CARD'}
    
    def __init__(self):
        """Initialize the PII detector tool."""
        pass
    
    def detect(self, data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Detect PII in extracted data.
        
        Args:
            data: Extracted data to scan for PII
            
        Returns:
            Dictionary mapping field names to list of PII findings
        """
        findings = {}
        
        for field_name, value in data.items():
            field_findings = self._scan_value(value)
            if field_findings:
                findings[field_name] = field_findings
        
        return findings
    
    def _scan_value(self, value: Any) -> List[Dict[str, Any]]:
        """
        Scan a value for PII.
        
        Args:
            value: Value to scan
            
        Returns:
            List of PII findings
        """
        findings = []
        
        if isinstance(value, str):
            findings.extend(self._scan_string(value))
        elif isinstance(value, dict):
            for v in value.values():
                findings.extend(self._scan_value(v))
        elif isinstance(value, list):
            for item in value:
                findings.extend(self._scan_value(item))
        
        return findings
    
    def _scan_string(self, text: str) -> List[Dict[str, Any]]:
        """
        Scan a string for PII patterns.
        
        Args:
            text: Text to scan
            
        Returns:
            List of PII findings
        """
        findings = []
        
        # Check for SSN
        if self.SSN_PATTERN.search(text):
            findings.append({'type': 'SSN', 'pattern': 'XXX-XX-XXXX'})
        
        # Check for phone numbers
        if self.PHONE_PATTERN.search(text):
            findings.append({'type': 'PHONE', 'pattern': 'XXX-XXX-XXXX'})
        
        # Check for email addresses
        if self.EMAIL_PATTERN.search(text):
            findings.append({'type': 'EMAIL', 'pattern': 'email@domain.com'})
        
        # Check for credit card numbers
        if self.CREDIT_CARD_PATTERN.search(text):
            findings.append({'type': 'CREDIT_CARD', 'pattern': 'XXXX-XXXX-XXXX-XXXX'})
        
        return findings


class OutputSynthesisQAAgent(ObservableAgent):
    """
    Agent responsible for synthesizing outputs from multiple pipelines,
    validating quality, and implementing feedback loops.
    
    Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 8.1, 8.2, 8.3, 9.1, 9.2, 10.1
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        redact_pii: bool = False,
        max_feedback_iterations: int = 3
    ):
        """
        Initialize the Output Synthesis & QA Agent.
        
        Args:
            llm_provider: LLM provider for reasoning and analysis
            redact_pii: Whether to redact PII (True) or just flag it (False)
            max_feedback_iterations: Maximum feedback loop iterations
        """
        super().__init__("output_synthesis_qa")
        self.llm = llm_provider
        self.validator = ValidatorTool()
        self.pii_detector = PIIDetectorTool()
        self.redact_pii = redact_pii
        self.max_feedback_iterations = max_feedback_iterations
        self.error_handler = ErrorHandler()
    
    async def _execute(
        self,
        structured_output: Optional[Dict[str, Any]] = None,
        unstructured_output: Optional[Dict[str, Any]] = None,
        previous_output: Optional[Dict[str, Any]] = None,
        desired_schema: Optional[Dict[str, Any]] = None,
        optional_schema: Optional[Dict[str, Any]] = None,
        feedback_iteration: int = 0,
        **kwargs
    ) -> SynthesizedOutput:
        """
        Execute output synthesis and quality assurance.
        
        Args:
            structured_output: Output from structured data pipeline
            unstructured_output: Output from unstructured data pipeline
            previous_output: Previous extraction results for stateful processing
            desired_schema: Required output schema
            optional_schema: Optional output schema
            feedback_iteration: Current feedback iteration count
            **kwargs: Additional arguments
            
        Returns:
            SynthesizedOutput with merged data and validation results
        """
        async with self.trace_operation("synthesize_and_validate"):
            # Merge outputs
            merged_output = self._merge_outputs(
                structured_output or {},
                unstructured_output or {},
                previous_output
            )
            
            # Validate completeness
            validation_result = self.validator.validate(
                data=merged_output,
                required_schema=desired_schema or {},
                optional_schema=optional_schema or {}
            )
            
            # Compute confidence scores
            confidence_scores = self._compute_confidence(
                merged_output,
                structured_output or {},
                unstructured_output or {}
            )
            
            # Track sources for each field
            sources = self._track_sources(
                merged_output,
                structured_output or {},
                unstructured_output or {},
                previous_output
            )
            
            # Detect PII
            pii_findings = self.pii_detector.detect(merged_output)
            if pii_findings:
                merged_output = self._handle_pii(merged_output, pii_findings)
                self.logger.warning(
                    f"PII detected in {len(pii_findings)} fields",
                    extra={"pii_fields": list(pii_findings.keys())}
                )
            
            # Determine if feedback loop is needed
            requires_feedback = (
                not validation_result.is_complete and
                feedback_iteration < self.max_feedback_iterations
            )
            
            feedback = None
            if requires_feedback:
                feedback = self._generate_feedback(
                    validation_result,
                    merged_output,
                    desired_schema or {},
                    feedback_iteration
                )
            
            return SynthesizedOutput(
                data=merged_output,
                confidence=confidence_scores,
                validation=validation_result,
                requires_feedback=requires_feedback,
                feedback=feedback,
                sources=sources
            )
    
    def _merge_outputs(
        self,
        structured_output: Dict[str, Any],
        unstructured_output: Dict[str, Any],
        previous_output: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Merge outputs from structured and unstructured pipelines with conflict resolution.
        
        Priority order:
        1. Structured data (most reliable)
        2. Unstructured data
        3. Previous output data
        
        Args:
            structured_output: Output from structured pipeline
            unstructured_output: Output from unstructured pipeline
            previous_output: Previous extraction results
            
        Returns:
            Merged output dictionary
        """
        merged = {}
        
        # Start with previous output as base
        if previous_output:
            merged.update(previous_output)
        
        # Add unstructured data (overwrites previous)
        for field, value in unstructured_output.items():
            if value is not None and not self._is_empty_value(value):
                merged[field] = value
        
        # Add structured data (highest priority, overwrites all)
        for field, value in structured_output.items():
            if value is not None and not self._is_empty_value(value):
                merged[field] = value
        
        # Handle conflicts where multiple sources have different values
        merged = self._resolve_conflicts(
            merged,
            structured_output,
            unstructured_output,
            previous_output
        )
        
        return merged
    
    def _resolve_conflicts(
        self,
        merged: Dict[str, Any],
        structured_output: Dict[str, Any],
        unstructured_output: Dict[str, Any],
        previous_output: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Resolve conflicts when the same field has different values from different sources.
        
        Args:
            merged: Current merged output
            structured_output: Structured pipeline output
            unstructured_output: Unstructured pipeline output
            previous_output: Previous output
            
        Returns:
            Merged output with conflicts resolved
        """
        # For list fields, merge unique values from all sources
        for field in merged.keys():
            values = []
            
            if field in structured_output and isinstance(structured_output[field], list):
                values.extend(structured_output[field])
            if field in unstructured_output and isinstance(unstructured_output[field], list):
                values.extend(unstructured_output[field])
            if previous_output and field in previous_output and isinstance(previous_output[field], list):
                values.extend(previous_output[field])
            
            if values:
                # Remove duplicates while preserving order
                seen = set()
                unique_values = []
                for v in values:
                    # Handle unhashable types
                    v_key = str(v) if isinstance(v, (dict, list)) else v
                    if v_key not in seen:
                        seen.add(v_key)
                        unique_values.append(v)
                
                if unique_values:
                    merged[field] = unique_values
        
        return merged
    
    def _compute_confidence(
        self,
        merged_output: Dict[str, Any],
        structured_output: Dict[str, Any],
        unstructured_output: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        Compute confidence scores for each field based on source and extraction method.
        
        Confidence scoring:
        - Structured data: 0.9 (high confidence)
        - Unstructured data: 0.7 (medium confidence)
        - Both sources agree: 0.95 (very high confidence)
        - Default: 0.5 (low confidence)
        
        Args:
            merged_output: Merged output data
            structured_output: Structured pipeline output
            unstructured_output: Unstructured pipeline output
            
        Returns:
            Dictionary mapping field names to confidence scores
        """
        confidence_scores = {}
        
        for field in merged_output.keys():
            in_structured = field in structured_output and structured_output[field] is not None
            in_unstructured = field in unstructured_output and unstructured_output[field] is not None
            
            if in_structured and in_unstructured:
                # Both sources have data - check if they agree
                if self._values_agree(structured_output[field], unstructured_output[field]):
                    confidence_scores[field] = 0.95
                else:
                    # Prefer structured but lower confidence due to conflict
                    confidence_scores[field] = 0.85
            elif in_structured:
                confidence_scores[field] = 0.9
            elif in_unstructured:
                confidence_scores[field] = 0.7
            else:
                # From previous output or unknown source
                confidence_scores[field] = 0.5
        
        return confidence_scores
    
    def _values_agree(self, value1: Any, value2: Any) -> bool:
        """Check if two values agree (are equivalent)."""
        # Handle None
        if value1 is None or value2 is None:
            return value1 == value2
        
        # Handle strings (case-insensitive comparison)
        if isinstance(value1, str) and isinstance(value2, str):
            return value1.strip().lower() == value2.strip().lower()
        
        # Handle lists (check if they have significant overlap)
        if isinstance(value1, list) and isinstance(value2, list):
            set1 = set(str(v) for v in value1)
            set2 = set(str(v) for v in value2)
            if not set1 or not set2:
                return False
            overlap = len(set1 & set2) / max(len(set1), len(set2))
            return overlap > 0.7
        
        # Default comparison
        return value1 == value2
    
    def _track_sources(
        self,
        merged_output: Dict[str, Any],
        structured_output: Dict[str, Any],
        unstructured_output: Dict[str, Any],
        previous_output: Optional[Dict[str, Any]]
    ) -> Dict[str, List[str]]:
        """
        Track which sources contributed to each field.
        
        Args:
            merged_output: Merged output data
            structured_output: Structured pipeline output
            unstructured_output: Unstructured pipeline output
            previous_output: Previous output
            
        Returns:
            Dictionary mapping field names to list of source identifiers
        """
        sources = {}
        
        for field in merged_output.keys():
            field_sources = []
            
            if field in structured_output and structured_output[field] is not None:
                field_sources.append("structured_pipeline")
            if field in unstructured_output and unstructured_output[field] is not None:
                field_sources.append("unstructured_pipeline")
            if previous_output and field in previous_output and previous_output[field] is not None:
                field_sources.append("previous_output")
            
            if not field_sources:
                field_sources.append("unknown")
            
            sources[field] = field_sources
        
        return sources
    
    def _handle_pii(
        self,
        data: Dict[str, Any],
        pii_findings: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        Handle PII by flagging or redacting based on configuration.
        
        Args:
            data: Data containing PII
            pii_findings: PII detection results
            
        Returns:
            Data with PII handled (flagged or redacted)
        """
        if not self.redact_pii:
            # Just flag PII, don't modify data
            return data
        
        # Redact PII
        redacted_data = {}
        for field, value in data.items():
            if field in pii_findings:
                redacted_data[field] = self._redact_value(value, pii_findings[field])
            else:
                redacted_data[field] = value
        
        return redacted_data
    
    def _redact_value(self, value: Any, findings: List[Dict[str, Any]]) -> Any:
        """
        Redact PII from a value.
        
        Args:
            value: Value containing PII
            findings: PII findings for this value
            
        Returns:
            Redacted value
        """
        if isinstance(value, str):
            redacted = value
            for finding in findings:
                pii_type = finding['type']
                if pii_type == 'SSN':
                    redacted = PIIDetectorTool.SSN_PATTERN.sub('[REDACTED-SSN]', redacted)
                elif pii_type == 'PHONE':
                    redacted = PIIDetectorTool.PHONE_PATTERN.sub('[REDACTED-PHONE]', redacted)
                elif pii_type == 'EMAIL':
                    redacted = PIIDetectorTool.EMAIL_PATTERN.sub('[REDACTED-EMAIL]', redacted)
                elif pii_type == 'CREDIT_CARD':
                    redacted = PIIDetectorTool.CREDIT_CARD_PATTERN.sub('[REDACTED-CC]', redacted)
            return redacted
        elif isinstance(value, dict):
            return {k: self._redact_value(v, findings) for k, v in value.items()}
        elif isinstance(value, list):
            return [self._redact_value(item, findings) for item in value]
        
        return value
    
    def _generate_feedback(
        self,
        validation_result: ValidationResult,
        current_output: Dict[str, Any],
        desired_schema: Dict[str, Any],
        iteration: int
    ) -> Dict[str, Any]:
        """
        Generate feedback for re-extraction when data is incomplete.
        
        Args:
            validation_result: Validation results
            current_output: Current merged output
            desired_schema: Required output schema
            iteration: Current feedback iteration
            
        Returns:
            Feedback dictionary with refined extraction criteria
        """
        feedback = {
            'iteration': iteration + 1,
            'missing_fields': validation_result.missing_required_fields,
            'quality_issues': validation_result.quality_issues,
            'refinement_hints': {},
            'search_strategies': {}
        }
        
        # Generate refinement hints for each missing field
        for field in validation_result.missing_required_fields:
            hints = self._generate_field_hints(field, desired_schema.get(field))
            feedback['refinement_hints'][field] = hints
            
            # Suggest alternative search strategies
            feedback['search_strategies'][field] = [
                'semantic_search',
                'chain_of_thought',
                'fuzzy_match'
            ]
        
        return feedback
    
    def _generate_field_hints(
        self,
        field_name: str,
        field_spec: Any
    ) -> List[str]:
        """
        Generate hints for extracting a missing field.
        
        Args:
            field_name: Name of the missing field
            field_spec: Field specification from schema
            
        Returns:
            List of extraction hints
        """
        hints = []
        
        # Generate hints based on field name
        hints.append(f"Look for variations of '{field_name}'")
        
        # Add common synonyms or related terms
        if 'name' in field_name.lower():
            hints.append("Check for full name, first name, last name, or title")
        elif 'date' in field_name.lower():
            hints.append("Look for dates in various formats (MM/DD/YYYY, YYYY-MM-DD, etc.)")
        elif 'email' in field_name.lower():
            hints.append("Search for email addresses or contact information")
        elif 'phone' in field_name.lower():
            hints.append("Look for phone numbers in various formats")
        elif 'address' in field_name.lower():
            hints.append("Check for street address, city, state, zip code")
        
        # Suggest broader search
        hints.append(f"Expand search to related sections or documents")
        hints.append(f"Try semantic search with broader context")
        
        return hints
    
    def _is_empty_value(self, value: Any) -> bool:
        """Check if a value is considered empty."""
        return self.validator._is_empty_value(value)
