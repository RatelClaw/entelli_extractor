"""
Financial analysis extraction engine for monetary values, transactions, and risk indicators.

This extractor specializes in financial domain-specific extraction with validation,
calculation logic, and sector-specific patterns for banking and finance.
"""

import asyncio
import logging
import re
from decimal import Decimal, InvalidOperation
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Union
from datetime import datetime, date
import json

from ..core.interfaces import BaseExtractor
from ..core.models import (
    ExtractionContext,
    ExtractionIntent,
    FieldResult,
    SourceType,
    TargetSector
)
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class FinancialExtractor(BaseExtractor):
    """
    Extraction engine specialized for financial analysis and data extraction.
    
    Focuses on monetary values, transactions, risk indicators, and financial
    calculations with domain-specific validation and sector patterns.
    """
    
    # Financial field categories
    MONETARY_FIELDS = {
        'amount', 'value', 'price', 'cost', 'revenue', 'profit', 'loss',
        'balance', 'payment', 'fee', 'interest', 'dividend', 'salary',
        'income', 'expense', 'budget', 'investment', 'loan', 'debt'
    }
    
    TRANSACTION_FIELDS = {
        'transaction', 'transfer', 'deposit', 'withdrawal', 'purchase',
        'sale', 'trade', 'exchange', 'payment_method', 'account',
        'reference', 'confirmation', 'status', 'timestamp'
    }
    
    RISK_FIELDS = {
        'risk', 'score', 'rating', 'probability', 'exposure', 'volatility',
        'variance', 'deviation', 'confidence', 'uncertainty', 'default',
        'credit_score', 'risk_level', 'assessment'
    }
    
    CALCULATION_FIELDS = {
        'ratio', 'percentage', 'rate', 'yield', 'return', 'growth',
        'margin', 'spread', 'multiple', 'index', 'benchmark', 'metric'
    }
    
    # Currency patterns for extraction
    CURRENCY_PATTERNS = {
        'USD': r'\$[\d,]+\.?\d*',
        'EUR': r'€[\d,]+\.?\d*',
        'GBP': r'£[\d,]+\.?\d*',
        'JPY': r'¥[\d,]+',
        'GENERIC': r'[\d,]+\.?\d*'
    }
    
    # Financial sector-specific patterns
    BANKING_PATTERNS = {
        'account_number': r'\b\d{8,12}\b',
        'routing_number': r'\b\d{9}\b',
        'swift_code': r'\b[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?\b',
        'iban': r'\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}\b'
    }
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize financial extractor with LLM provider."""
        self.llm_provider = llm_provider
        self.supported_intents = {ExtractionIntent.FINANCIAL_ANALYSIS}
        self.supported_sectors = {TargetSector.FINANCE}
        
    def supports_intent(self, intent: str) -> bool:
        """Check if extractor supports given intent."""
        try:
            if isinstance(intent, str):
                intent_enum = ExtractionIntent(intent)
            else:
                intent_enum = intent
            return intent_enum in self.supported_intents
        except ValueError:
            return False
    
    async def extract(self, context: ExtractionContext) -> AsyncIterator[FieldResult]:
        """
        Extract financial data based on context and available sources.
        
        Args:
            context: Extraction context with intent, schema, and requirements
            
        Yields:
            FieldResult: Individual field extraction results with financial validation
        """
        logger.info(f"Starting financial extraction for request {context.request_id}")
        
        if not self.supports_intent(context.intent):
            raise ValueError(f"FinancialExtractor does not support intent: {context.intent}")
        
        # Categorize output fields by financial type
        field_categories = self._categorize_financial_fields(context.output_schema)
        
        # Extract monetary values with currency normalization
        async for result in self._extract_monetary_values(context, field_categories['monetary']):
            yield result
            
        # Extract transaction data with validation
        async for result in self._extract_transaction_data(context, field_categories['transactions']):
            yield result
            
        # Extract risk indicators and scores
        async for result in self._extract_risk_indicators(context, field_categories['risk']):
            yield result
            
        # Perform financial calculations and derived metrics
        async for result in self._calculate_financial_metrics(context, field_categories['calculations']):
            yield result
    
    def _categorize_financial_fields(self, output_schema: Dict[str, Any]) -> Dict[str, List[str]]:
        """Categorize output fields by financial data type."""
        categories = {
            'monetary': [],
            'transactions': [],
            'risk': [],
            'calculations': []
        }
        
        for field_name in output_schema.keys():
            field_lower = field_name.lower()
            
            # Check calculation fields first (more specific)
            if any(calc_field in field_lower for calc_field in self.CALCULATION_FIELDS):
                categories['calculations'].append(field_name)
            elif any(risk_field in field_lower for risk_field in self.RISK_FIELDS):
                categories['risk'].append(field_name)
            elif any(trans_field in field_lower for trans_field in self.TRANSACTION_FIELDS):
                categories['transactions'].append(field_name)
            elif any(monetary_field in field_lower for monetary_field in self.MONETARY_FIELDS):
                categories['monetary'].append(field_name)
            else:
                # Default to monetary for unclassified financial fields
                categories['monetary'].append(field_name)
        
        return categories
    
    async def _extract_monetary_values(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract and normalize monetary values with currency handling."""
        if not field_names:
            return
            
        logger.debug(f"Extracting monetary fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Extract monetary value from sources
                raw_value = await self._extract_monetary_from_sources(
                    field_name, field_spec, context
                )
                
                if raw_value:
                    # Normalize and validate monetary value
                    normalized_value = await self._normalize_monetary_value(raw_value, context)
                    
                    # Validate against financial rules
                    validation_result = self._validate_monetary_value(normalized_value, field_spec)
                    
                    yield FieldResult(
                        field_name=field_name,
                        data=normalized_value,
                        confidence=validation_result['confidence'],
                        source="financial_monetary",
                        metadata={
                            'currency': normalized_value.get('currency', 'USD'),
                            'validation': validation_result,
                            'extraction_method': 'pattern_and_llm'
                        }
                    )
                else:
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="financial_monetary",
                        error=f"Could not extract monetary value for: {field_name}"
                    )
                    
            except Exception as e:
                logger.error(f"Monetary extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="financial_monetary",
                    error=f"Monetary extraction error: {str(e)}"
                )
    
    async def _extract_transaction_data(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract transaction data with financial validation."""
        if not field_names:
            return
            
        logger.debug(f"Extracting transaction fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Extract transaction information
                transaction_data = await self._extract_transaction_from_sources(
                    field_name, field_spec, context
                )
                
                if transaction_data:
                    # Validate transaction data
                    validation_result = self._validate_transaction_data(transaction_data, context)
                    
                    yield FieldResult(
                        field_name=field_name,
                        data=transaction_data,
                        confidence=validation_result['confidence'],
                        source="financial_transactions",
                        metadata={
                            'validation': validation_result,
                            'transaction_type': transaction_data.get('type', 'unknown')
                        }
                    )
                else:
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="financial_transactions",
                        error=f"Could not extract transaction data for: {field_name}"
                    )
                    
            except Exception as e:
                logger.error(f"Transaction extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="financial_transactions",
                    error=f"Transaction extraction error: {str(e)}"
                )
    
    async def _extract_risk_indicators(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract risk indicators and scores with financial domain validation."""
        if not field_names:
            return
            
        logger.debug(f"Extracting risk fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Extract risk indicators
                risk_data = await self._extract_risk_from_sources(
                    field_name, field_spec, context
                )
                
                if risk_data:
                    # Validate and normalize risk scores
                    normalized_risk = self._normalize_risk_indicators(risk_data, field_spec)
                    
                    yield FieldResult(
                        field_name=field_name,
                        data=normalized_risk,
                        confidence=self._calculate_risk_confidence(normalized_risk),
                        source="financial_risk",
                        metadata={
                            'risk_type': normalized_risk.get('type', 'general'),
                            'scale': normalized_risk.get('scale', '0-100')
                        }
                    )
                else:
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="financial_risk",
                        error=f"Could not extract risk indicators for: {field_name}"
                    )
                    
            except Exception as e:
                logger.error(f"Risk extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="financial_risk",
                    error=f"Risk extraction error: {str(e)}"
                )
    
    async def _calculate_financial_metrics(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Calculate derived financial metrics and ratios."""
        if not field_names:
            return
            
        logger.debug(f"Calculating financial metrics: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Calculate financial metric
                calculated_value = await self._calculate_financial_metric(
                    field_name, field_spec, context
                )
                
                if calculated_value is not None:
                    # Validate calculation result
                    validation_result = self._validate_calculation(calculated_value, field_spec)
                    
                    yield FieldResult(
                        field_name=field_name,
                        data=calculated_value,
                        confidence=validation_result['confidence'],
                        source="financial_calculations",
                        metadata={
                            'calculation_method': validation_result.get('method', 'derived'),
                            'validation': validation_result
                        }
                    )
                else:
                    yield FieldResult(
                        field_name=field_name,
                        data=None,
                        confidence=0.0,
                        source="financial_calculations",
                        error=f"Could not calculate financial metric: {field_name}"
                    )
                    
            except Exception as e:
                logger.error(f"Financial calculation failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="financial_calculations",
                    error=f"Calculation error: {str(e)}"
                )
    
    async def _extract_monetary_from_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext
    ) -> Optional[Dict[str, Any]]:
        """Extract monetary values using pattern matching and LLM analysis."""
        
        # First try pattern-based extraction
        pattern_result = self._extract_monetary_patterns(field_name, context)
        
        if pattern_result:
            return pattern_result
        
        # Fall back to LLM-based extraction
        prompt = f"""
        Extract the monetary value for the field '{field_name}' from the provided financial data.
        
        Context: {context.instructions or 'Financial data extraction'}
        Sector: {context.sector}
        
        Look for:
        1. Numerical amounts with currency symbols
        2. Written amounts (e.g., "one thousand dollars")
        3. Financial figures in tables or statements
        4. Transaction amounts
        
        Return the result as JSON with:
        - amount: numerical value
        - currency: currency code (USD, EUR, etc.)
        - confidence: extraction confidence (0-1)
        - source_text: original text containing the value
        
        If no monetary value is found, return null.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            if response and response.strip() != 'null':
                return json.loads(response)
        except Exception as e:
            logger.warning(f"LLM monetary extraction failed: {e}")
        
        return None
    
    def _extract_monetary_patterns(
        self, 
        field_name: str, 
        context: ExtractionContext
    ) -> Optional[Dict[str, Any]]:
        """Extract monetary values using regex patterns."""
        
        # This would analyze actual source text in a real implementation
        # For now, return a placeholder pattern match
        
        # Simulate finding a monetary pattern
        sample_text = f"The {field_name} is $1,234.56"
        
        for currency, pattern in self.CURRENCY_PATTERNS.items():
            matches = re.findall(pattern, sample_text)
            if matches:
                amount_str = matches[0].replace('$', '').replace('€', '').replace('£', '').replace('¥', '').replace(',', '')
                try:
                    amount = float(amount_str)
                    return {
                        'amount': amount,
                        'currency': currency if currency != 'GENERIC' else 'USD',
                        'confidence': 0.9,
                        'source_text': sample_text,
                        'extraction_method': 'pattern_matching'
                    }
                except ValueError:
                    continue
        
        return None
    
    async def _normalize_monetary_value(
        self, 
        raw_value: Dict[str, Any], 
        context: ExtractionContext
    ) -> Dict[str, Any]:
        """Normalize monetary value with currency conversion and formatting."""
        
        normalized = raw_value.copy()
        
        # Ensure amount is a proper decimal
        try:
            normalized['amount'] = float(normalized['amount'])
        except (ValueError, TypeError):
            normalized['amount'] = 0.0
            normalized['confidence'] *= 0.5
        
        # Standardize currency code
        currency = normalized.get('currency', 'USD').upper()
        if len(currency) != 3:
            currency = 'USD'
        normalized['currency'] = currency
        
        # Add formatting
        normalized['formatted'] = f"{currency} {normalized['amount']:,.2f}"
        
        # Add conversion to USD if different currency
        if currency != 'USD':
            # In a real implementation, this would use live exchange rates
            normalized['usd_equivalent'] = normalized['amount'] * 1.0  # Placeholder conversion
        
        return normalized
    
    def _validate_monetary_value(
        self, 
        value: Dict[str, Any], 
        field_spec: Any
    ) -> Dict[str, Any]:
        """Validate monetary value against financial rules and constraints."""
        
        validation = {
            'is_valid': True,
            'confidence': value.get('confidence', 0.5),
            'issues': []
        }
        
        amount = value.get('amount', 0)
        
        # Check for reasonable amount ranges
        if amount < 0:
            validation['issues'].append('Negative amount detected')
            validation['confidence'] *= 0.8
        
        if amount > 1_000_000_000:  # 1 billion threshold
            validation['issues'].append('Unusually large amount')
            validation['confidence'] *= 0.9
        
        # Check currency validity
        currency = value.get('currency', '')
        if len(currency) != 3:
            validation['issues'].append('Invalid currency code')
            validation['confidence'] *= 0.7
        
        # Overall validation
        if validation['issues']:
            validation['is_valid'] = len(validation['issues']) <= 1
        
        return validation
    
    async def _extract_transaction_from_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext
    ) -> Optional[Dict[str, Any]]:
        """Extract transaction data from financial sources."""
        
        prompt = f"""
        Extract transaction information for the field '{field_name}' from the provided financial data.
        
        Context: {context.instructions or 'Transaction data extraction'}
        Sector: {context.sector}
        
        Look for:
        1. Transaction amounts and currencies
        2. Transaction dates and times
        3. Account numbers and references
        4. Transaction types (debit, credit, transfer, etc.)
        5. Merchant or counterparty information
        
        Return as JSON with:
        - amount: transaction amount
        - currency: currency code
        - date: transaction date (ISO format)
        - type: transaction type
        - reference: transaction reference/ID
        - account: account information
        - counterparty: other party in transaction
        - status: transaction status
        
        If no transaction data is found, return null.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            if response and response.strip() != 'null':
                transaction_data = json.loads(response)
                
                # Add validation metadata
                transaction_data['extracted_at'] = datetime.utcnow().isoformat()
                transaction_data['extraction_confidence'] = 0.7
                
                return transaction_data
        except Exception as e:
            logger.warning(f"Transaction extraction failed: {e}")
        
        return None
    
    def _validate_transaction_data(
        self, 
        transaction: Dict[str, Any], 
        context: ExtractionContext
    ) -> Dict[str, Any]:
        """Validate transaction data for completeness and accuracy."""
        
        validation = {
            'is_valid': True,
            'confidence': transaction.get('extraction_confidence', 0.5),
            'issues': []
        }
        
        # Check required fields
        required_fields = ['amount', 'type']
        for field in required_fields:
            if not transaction.get(field):
                validation['issues'].append(f'Missing required field: {field}')
                validation['confidence'] *= 0.8
        
        # Validate transaction type
        valid_types = {'debit', 'credit', 'transfer', 'payment', 'deposit', 'withdrawal'}
        trans_type = transaction.get('type', '').lower()
        if trans_type and trans_type not in valid_types:
            validation['issues'].append(f'Unknown transaction type: {trans_type}')
            validation['confidence'] *= 0.9
        
        # Validate amount
        amount = transaction.get('amount')
        if amount is not None:
            try:
                float(amount)
            except (ValueError, TypeError):
                validation['issues'].append('Invalid amount format')
                validation['confidence'] *= 0.7
        
        # Overall validation
        validation['is_valid'] = len(validation['issues']) <= 1
        
        return validation
    
    async def _extract_risk_from_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext
    ) -> Optional[Dict[str, Any]]:
        """Extract risk indicators and scores from financial data."""
        
        prompt = f"""
        Extract risk indicators for the field '{field_name}' from the provided financial data.
        
        Context: {context.instructions or 'Risk assessment extraction'}
        Sector: {context.sector}
        
        Look for:
        1. Credit scores and ratings
        2. Risk percentages and probabilities
        3. Volatility measures
        4. Default indicators
        5. Risk classifications (low, medium, high)
        
        Return as JSON with:
        - score: numerical risk score
        - scale: scale used (e.g., "0-100", "1-10")
        - type: risk type (credit, market, operational, etc.)
        - rating: letter rating if applicable (AAA, BB+, etc.)
        - probability: risk probability as percentage
        - classification: risk level (low, medium, high)
        
        If no risk data is found, return null.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            if response and response.strip() != 'null':
                return json.loads(response)
        except Exception as e:
            logger.warning(f"Risk extraction failed: {e}")
        
        return None
    
    def _normalize_risk_indicators(
        self, 
        risk_data: Dict[str, Any], 
        field_spec: Any
    ) -> Dict[str, Any]:
        """Normalize risk indicators to standard scales and formats."""
        
        normalized = risk_data.copy()
        
        # Normalize score to 0-100 scale if needed
        score = risk_data.get('score')
        scale = risk_data.get('scale', '0-100')
        
        if score is not None and scale != '0-100':
            if scale == '1-10':
                normalized['score'] = (float(score) - 1) * 100 / 9
                normalized['original_score'] = score
                normalized['original_scale'] = scale
                normalized['scale'] = '0-100'
        
        # Standardize classification
        classification = risk_data.get('classification', '').lower()
        if classification in ['low', 'medium', 'high']:
            normalized['classification'] = classification
        elif score is not None:
            # Derive classification from score
            score_val = float(normalized.get('score', score))
            if score_val <= 30:
                normalized['classification'] = 'low'
            elif score_val <= 70:
                normalized['classification'] = 'medium'
            else:
                normalized['classification'] = 'high'
        
        return normalized
    
    def _calculate_risk_confidence(self, risk_data: Dict[str, Any]) -> float:
        """Calculate confidence score for risk indicator extraction."""
        
        base_confidence = 0.7
        
        # Increase confidence if multiple risk indicators are present
        indicators = ['score', 'rating', 'probability', 'classification']
        present_indicators = sum(1 for ind in indicators if risk_data.get(ind) is not None)
        
        indicator_bonus = min(present_indicators * 0.1, 0.2)
        
        # Decrease confidence for unusual values
        score = risk_data.get('score')
        if score is not None:
            try:
                score_val = float(score)
                if score_val < 0 or score_val > 100:
                    base_confidence *= 0.8
            except (ValueError, TypeError):
                base_confidence *= 0.7
        
        return min(base_confidence + indicator_bonus, 1.0)
    
    async def _calculate_financial_metric(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext
    ) -> Optional[Union[float, Dict[str, Any]]]:
        """Calculate derived financial metrics and ratios."""
        
        prompt = f"""
        Calculate the financial metric '{field_name}' based on the available financial data.
        
        Context: {context.instructions or 'Financial metric calculation'}
        Sector: {context.sector}
        
        Common financial calculations:
        1. Ratios (P/E, debt-to-equity, current ratio)
        2. Percentages (growth rate, margin, yield)
        3. Returns (ROI, ROE, ROA)
        4. Risk metrics (beta, volatility, VaR)
        
        If this is a standard financial metric, perform the calculation.
        If raw data is insufficient, indicate what data is needed.
        
        Return as JSON with:
        - value: calculated value
        - formula: formula used
        - inputs: input values used
        - unit: unit of measurement (%, ratio, currency)
        - confidence: calculation confidence
        
        If calculation is not possible, return null.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            if response and response.strip() != 'null':
                result = json.loads(response)
                
                # Validate calculation result
                if 'value' in result:
                    return result
        except Exception as e:
            logger.warning(f"Financial calculation failed: {e}")
        
        return None
    
    def _validate_calculation(
        self, 
        calculation: Dict[str, Any], 
        field_spec: Any
    ) -> Dict[str, Any]:
        """Validate financial calculation results."""
        
        validation = {
            'is_valid': True,
            'confidence': calculation.get('confidence', 0.6),
            'method': calculation.get('formula', 'derived'),
            'issues': []
        }
        
        value = calculation.get('value')
        
        # Check for reasonable values
        if value is not None:
            try:
                val = float(value)
                
                # Check for extreme values that might indicate errors
                if abs(val) > 1000000:  # Very large values
                    validation['issues'].append('Unusually large calculated value')
                    validation['confidence'] *= 0.9
                
                if val != val:  # NaN check
                    validation['issues'].append('Calculation resulted in NaN')
                    validation['confidence'] *= 0.5
                    validation['is_valid'] = False
                    
            except (ValueError, TypeError):
                validation['issues'].append('Invalid calculation result format')
                validation['confidence'] *= 0.6
                validation['is_valid'] = False
        
        # Check if formula is provided for transparency
        if not calculation.get('formula'):
            validation['issues'].append('No calculation formula provided')
            validation['confidence'] *= 0.9
        
        return validation