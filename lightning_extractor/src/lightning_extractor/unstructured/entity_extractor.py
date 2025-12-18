"""
Entity extraction using NER and LLM-based methods.

This module provides intelligent entity extraction from unstructured text
using both traditional NLP techniques and modern LLM-based approaches.
"""

import asyncio
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from ..core.models import ExtractionContext
from ..llm.provider import LLMProvider
from .models import ParsedDocument, DocumentChunk

logger = logging.getLogger(__name__)


class EntityType:
    """Common entity types for extraction."""
    PERSON = "PERSON"
    ORGANIZATION = "ORGANIZATION"
    LOCATION = "LOCATION"
    DATE = "DATE"
    TIME = "TIME"
    MONEY = "MONEY"
    PERCENT = "PERCENT"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    URL = "URL"
    CUSTOM = "CUSTOM"


class Entity:
    """Extracted entity with metadata."""
    
    def __init__(
        self,
        text: str,
        entity_type: str,
        start_pos: int,
        end_pos: int,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.text = text
        self.entity_type = entity_type
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.confidence = confidence
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entity to dictionary."""
        return {
            "text": self.text,
            "type": self.entity_type,
            "start_pos": self.start_pos,
            "end_pos": self.end_pos,
            "confidence": self.confidence,
            "metadata": self.metadata
        }


class RegexEntityExtractor:
    """Rule-based entity extraction using regular expressions."""
    
    def __init__(self):
        """Initialize regex patterns for common entity types."""
        self.patterns = {
            EntityType.EMAIL: re.compile(
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            ),
            EntityType.PHONE: re.compile(
                r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})'
            ),
            EntityType.URL: re.compile(
                r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:\w*))?)?'
            ),
            EntityType.DATE: re.compile(
                r'\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}|'
                r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}|'
                r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b',
                re.IGNORECASE
            ),
            EntityType.MONEY: re.compile(
                r'\$\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\b\d{1,3}(?:,\d{3})*(?:\.\d{2})?\s*(?:dollars?|USD|usd)\b',
                re.IGNORECASE
            ),
            EntityType.PERCENT: re.compile(
                r'\b\d+(?:\.\d+)?%|\b\d+(?:\.\d+)?\s*percent\b',
                re.IGNORECASE
            )
        }
    
    def extract_entities(self, text: str) -> List[Entity]:
        """Extract entities using regex patterns."""
        entities = []
        
        for entity_type, pattern in self.patterns.items():
            for match in pattern.finditer(text):
                entity = Entity(
                    text=match.group(),
                    entity_type=entity_type,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    confidence=0.9,  # High confidence for regex matches
                    metadata={"extraction_method": "regex"}
                )
                entities.append(entity)
        
        return entities


class NEREntityExtractor:
    """Named Entity Recognition using spaCy or similar libraries."""
    
    def __init__(self):
        """Initialize NER model."""
        self.nlp = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize spaCy NER model."""
        try:
            import spacy
            
            # Try to load English model
            try:
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("Loaded spaCy en_core_web_sm model")
            except OSError:
                try:
                    self.nlp = spacy.load("en_core_web_md")
                    logger.info("Loaded spaCy en_core_web_md model")
                except OSError:
                    logger.warning("No spaCy English model found. Install with: python -m spacy download en_core_web_sm")
                    self.nlp = None
                    
        except ImportError:
            logger.warning("spaCy not available. Install with: pip install spacy")
            self.nlp = None
    
    def extract_entities(self, text: str) -> List[Entity]:
        """Extract entities using NER model."""
        if not self.nlp:
            return []
        
        entities = []
        
        try:
            doc = self.nlp(text)
            
            for ent in doc.ents:
                entity = Entity(
                    text=ent.text,
                    entity_type=ent.label_,
                    start_pos=ent.start_char,
                    end_pos=ent.end_char,
                    confidence=0.8,  # Good confidence for NER
                    metadata={
                        "extraction_method": "ner",
                        "spacy_label": ent.label_,
                        "spacy_description": spacy.explain(ent.label_) if 'spacy' in locals() else ""
                    }
                )
                entities.append(entity)
                
        except Exception as e:
            logger.error(f"NER extraction failed: {e}")
        
        return entities


class LLMEntityExtractor:
    """LLM-based entity extraction for custom and complex entities."""
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize LLM entity extractor."""
        self.llm_provider = llm_provider
    
    async def extract_entities(
        self,
        text: str,
        entity_types: List[str],
        context: Optional[ExtractionContext] = None
    ) -> List[Entity]:
        """Extract entities using LLM."""
        if not entity_types:
            return []
        
        # Build extraction prompt
        prompt = self._build_extraction_prompt(text, entity_types, context)
        
        try:
            # Get LLM response
            response = await self.llm_provider.generate(prompt)
            
            # Parse entities from response
            entities = self._parse_llm_response(response, text)
            
            return entities
            
        except Exception as e:
            logger.error(f"LLM entity extraction failed: {e}")
            return []
    
    def _build_extraction_prompt(
        self,
        text: str,
        entity_types: List[str],
        context: Optional[ExtractionContext] = None
    ) -> str:
        """Build prompt for LLM entity extraction."""
        entity_list = ", ".join(entity_types)
        
        prompt = f"""
        Extract entities of the following types from the given text:
        Entity Types: {entity_list}
        
        Text:
        {text}
        
        Please respond with a JSON array of entities in this format:
        [
            {{
                "text": "entity text",
                "type": "entity type",
                "start_pos": start_position,
                "end_pos": end_position,
                "confidence": confidence_score
            }}
        ]
        
        Only include entities that are clearly present in the text.
        """
        
        if context:
            prompt += f"\nContext: Intent={context.intent}, Sector={context.sector}"
        
        return prompt.strip()
    
    def _parse_llm_response(self, response: str, original_text: str) -> List[Entity]:
        """Parse entities from LLM response."""
        entities = []
        
        try:
            import json
            
            # Try to extract JSON from response
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                entity_data = json.loads(json_str)
                
                for item in entity_data:
                    # Validate entity data
                    if not all(key in item for key in ["text", "type"]):
                        continue
                    
                    # Find actual positions if not provided
                    start_pos = item.get("start_pos")
                    end_pos = item.get("end_pos")
                    
                    if start_pos is None or end_pos is None:
                        # Search for entity text in original text
                        entity_text = item["text"]
                        pos = original_text.find(entity_text)
                        if pos >= 0:
                            start_pos = pos
                            end_pos = pos + len(entity_text)
                        else:
                            continue
                    
                    entity = Entity(
                        text=item["text"],
                        entity_type=item["type"],
                        start_pos=start_pos,
                        end_pos=end_pos,
                        confidence=item.get("confidence", 0.7),
                        metadata={"extraction_method": "llm"}
                    )
                    entities.append(entity)
                    
        except Exception as e:
            logger.error(f"Failed to parse LLM entity response: {e}")
        
        return entities


class EntityExtractor:
    """
    Unified entity extractor combining multiple extraction methods.
    
    Uses regex, NER, and LLM-based extraction for comprehensive entity detection.
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize entity extractor with all methods."""
        self.regex_extractor = RegexEntityExtractor()
        self.ner_extractor = NEREntityExtractor()
        self.llm_extractor = LLMEntityExtractor(llm_provider)
    
    async def extract_entities(
        self,
        text: str,
        entity_types: Optional[List[str]] = None,
        context: Optional[ExtractionContext] = None,
        use_methods: Optional[List[str]] = None
    ) -> List[Entity]:
        """
        Extract entities using multiple methods.
        
        Args:
            text: Text to extract entities from
            entity_types: Specific entity types to extract (None for all)
            context: Extraction context for LLM guidance
            use_methods: Methods to use ["regex", "ner", "llm"] (None for all)
            
        Returns:
            List of extracted entities
        """
        if use_methods is None:
            use_methods = ["regex", "ner", "llm"]
        
        all_entities = []
        
        # Regex extraction
        if "regex" in use_methods:
            regex_entities = self.regex_extractor.extract_entities(text)
            all_entities.extend(regex_entities)
        
        # NER extraction
        if "ner" in use_methods:
            ner_entities = self.ner_extractor.extract_entities(text)
            all_entities.extend(ner_entities)
        
        # LLM extraction for custom types
        if "llm" in use_methods and entity_types:
            # Filter for custom entity types not covered by regex/NER
            custom_types = [
                et for et in entity_types 
                if et not in [EntityType.EMAIL, EntityType.PHONE, EntityType.URL, 
                             EntityType.DATE, EntityType.MONEY, EntityType.PERCENT,
                             "PERSON", "ORG", "GPE", "DATE", "TIME", "MONEY", "PERCENT"]
            ]
            
            if custom_types:
                llm_entities = await self.llm_extractor.extract_entities(
                    text, custom_types, context
                )
                all_entities.extend(llm_entities)
        
        # Deduplicate and merge overlapping entities
        deduplicated_entities = self._deduplicate_entities(all_entities)
        
        # Filter by requested entity types
        if entity_types:
            deduplicated_entities = [
                e for e in deduplicated_entities 
                if e.entity_type in entity_types
            ]
        
        return deduplicated_entities
    
    def _deduplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """Remove duplicate and overlapping entities."""
        if not entities:
            return []
        
        # Sort by start position
        sorted_entities = sorted(entities, key=lambda e: (e.start_pos, e.end_pos))
        
        deduplicated = []
        
        for entity in sorted_entities:
            # Check for overlap with existing entities
            overlaps = False
            
            for existing in deduplicated:
                # Check if entities overlap
                if (entity.start_pos < existing.end_pos and 
                    entity.end_pos > existing.start_pos):
                    
                    # Keep entity with higher confidence
                    if entity.confidence > existing.confidence:
                        deduplicated.remove(existing)
                        deduplicated.append(entity)
                    
                    overlaps = True
                    break
            
            if not overlaps:
                deduplicated.append(entity)
        
        return deduplicated


class ChatDataProcessor:
    """
    Processor for dynamic JSON and conversational data.
    
    Handles chat logs, conversation data, and dynamic JSON structures.
    """
    
    def __init__(self, entity_extractor: EntityExtractor):
        """Initialize chat data processor."""
        self.entity_extractor = entity_extractor
    
    async def process_chat_data(
        self,
        chat_data: List[Dict[str, Any]],
        context: ExtractionContext
    ) -> Dict[str, Any]:
        """
        Process chat/conversation data for entity extraction.
        
        Args:
            chat_data: List of chat messages or conversation entries
            context: Extraction context
            
        Returns:
            Processed data with extracted entities and metadata
        """
        processed_messages = []
        all_entities = []
        
        for i, message in enumerate(chat_data):
            processed_message = await self._process_single_message(
                message, i, context
            )
            processed_messages.append(processed_message)
            
            # Collect entities from message
            if "entities" in processed_message:
                all_entities.extend(processed_message["entities"])
        
        # Aggregate statistics
        stats = self._calculate_chat_stats(processed_messages, all_entities)
        
        return {
            "messages": processed_messages,
            "entities": all_entities,
            "statistics": stats,
            "total_messages": len(processed_messages)
        }
    
    async def _process_single_message(
        self,
        message: Dict[str, Any],
        index: int,
        context: ExtractionContext
    ) -> Dict[str, Any]:
        """Process a single chat message."""
        # Extract text content from message
        text_content = self._extract_text_from_message(message)
        
        # Extract entities from text
        entities = []
        if text_content:
            entities = await self.entity_extractor.extract_entities(
                text_content, context=context
            )
        
        # Build processed message
        processed = {
            "index": index,
            "original": message,
            "text_content": text_content,
            "entities": [entity.to_dict() for entity in entities],
            "metadata": {
                "entity_count": len(entities),
                "text_length": len(text_content) if text_content else 0,
                "timestamp": message.get("timestamp"),
                "sender": message.get("sender", message.get("user", message.get("author")))
            }
        }
        
        return processed
    
    def _extract_text_from_message(self, message: Dict[str, Any]) -> str:
        """Extract text content from various message formats."""
        # Common text fields in chat messages
        text_fields = ["text", "content", "message", "body", "msg"]
        
        for field in text_fields:
            if field in message and isinstance(message[field], str):
                return message[field]
        
        # If no direct text field, try to concatenate string values
        text_parts = []
        for key, value in message.items():
            if isinstance(value, str) and len(value) > 0:
                text_parts.append(value)
        
        return " ".join(text_parts) if text_parts else ""
    
    def _calculate_chat_stats(
        self,
        messages: List[Dict[str, Any]],
        entities: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate statistics for chat data."""
        if not messages:
            return {}
        
        # Entity type distribution
        entity_types = {}
        for entity in entities:
            entity_type = entity.get("type", "UNKNOWN")
            entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
        
        # Message statistics
        total_text_length = sum(
            msg["metadata"]["text_length"] for msg in messages
        )
        
        avg_message_length = total_text_length / len(messages) if messages else 0
        
        # Sender statistics
        senders = {}
        for msg in messages:
            sender = msg["metadata"].get("sender", "unknown")
            senders[sender] = senders.get(sender, 0) + 1
        
        return {
            "total_entities": len(entities),
            "entity_types": entity_types,
            "total_text_length": total_text_length,
            "average_message_length": avg_message_length,
            "unique_senders": len(senders),
            "sender_distribution": senders
        }