"""
Knowledge graph extraction engine for entity and relationship identification.

This extractor specializes in identifying entities as nodes with types and properties,
and extracting relationships as edges with labels and weights for knowledge graph construction.
"""

import asyncio
import logging
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Tuple
from datetime import datetime
import json

from ..core.interfaces import BaseExtractor
from ..core.models import (
    ExtractionContext,
    ExtractionIntent,
    FieldResult,
    SourceType
)
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class KnowledgeGraphExtractor(BaseExtractor):
    """
    Extraction engine specialized for knowledge graph construction.
    
    Identifies entities as nodes with types and properties, and extracts
    relationships as edges with labels and weights for graph databases.
    """
    
    # Common entity types for knowledge graphs
    ENTITY_TYPES = {
        'PERSON', 'ORGANIZATION', 'LOCATION', 'EVENT', 'CONCEPT',
        'PRODUCT', 'SERVICE', 'TECHNOLOGY', 'DOCUMENT', 'TOPIC',
        'SKILL', 'ROLE', 'PROJECT', 'PROCESS', 'METRIC'
    }
    
    # Common relationship types
    RELATIONSHIP_TYPES = {
        'WORKS_FOR', 'LOCATED_IN', 'PART_OF', 'RELATED_TO', 'DEPENDS_ON',
        'CREATES', 'USES', 'MANAGES', 'COLLABORATES_WITH', 'INFLUENCES',
        'CONTAINS', 'BELONGS_TO', 'PRECEDES', 'FOLLOWS', 'SIMILAR_TO'
    }
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize knowledge graph extractor with LLM provider."""
        self.llm_provider = llm_provider
        self.supported_intents = {ExtractionIntent.KNOWLEDGE_GRAPH}
        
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
        Extract knowledge graph components based on context and available sources.
        
        Args:
            context: Extraction context with intent, schema, and requirements
            
        Yields:
            FieldResult: Individual extraction results for entities and relationships
        """
        logger.info(f"Starting knowledge graph extraction for request {context.request_id}")
        
        if not self.supports_intent(context.intent):
            raise ValueError(f"KnowledgeGraphExtractor does not support intent: {context.intent}")
        
        # Categorize output fields by graph component type
        field_categories = self._categorize_graph_fields(context.output_schema)
        
        # Extract entities (nodes)
        async for result in self._extract_entities(context, field_categories['entities']):
            yield result
            
        # Extract relationships (edges)
        async for result in self._extract_relationships(context, field_categories['relationships']):
            yield result
            
        # Extract hierarchical structures
        async for result in self._extract_hierarchies(context, field_categories['hierarchies']):
            yield result
            
        # Extract associative relationships
        async for result in self._extract_associations(context, field_categories['associations']):
            yield result
    
    def _categorize_graph_fields(self, output_schema: Dict[str, Any]) -> Dict[str, List[str]]:
        """Categorize output fields by knowledge graph component type."""
        categories = {
            'entities': [],
            'relationships': [],
            'hierarchies': [],
            'associations': []
        }
        
        for field_name in output_schema.keys():
            field_lower = field_name.lower()
            
            if any(term in field_lower for term in ['entity', 'node', 'object', 'item']):
                categories['entities'].append(field_name)
            elif any(term in field_lower for term in ['relationship', 'edge', 'connection', 'link']):
                categories['relationships'].append(field_name)
            elif any(term in field_lower for term in ['hierarchy', 'parent', 'child', 'tree']):
                categories['hierarchies'].append(field_name)
            elif any(term in field_lower for term in ['association', 'similarity', 'cluster', 'group']):
                categories['associations'].append(field_name)
            else:
                # Default to entities for unclassified fields
                categories['entities'].append(field_name)
        
        return categories
    
    async def _extract_entities(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract entities as nodes with types and properties."""
        if not field_names:
            return
            
        logger.debug(f"Extracting entity fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Extract entities from all available sources
                entities = await self._identify_entities_from_sources(context, field_name, field_spec)
                
                # Enrich entities with properties and types
                enriched_entities = await self._enrich_entities(entities, context)
                
                yield FieldResult(
                    field_name=field_name,
                    data=enriched_entities,
                    confidence=self._calculate_entity_confidence(enriched_entities),
                    source="knowledge_graph_entities",
                    metadata={
                        'entity_count': len(enriched_entities),
                        'entity_types': list(set(e.get('type', 'UNKNOWN') for e in enriched_entities))
                    }
                )
                
            except Exception as e:
                logger.error(f"Entity extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=[],
                    confidence=0.0,
                    source="knowledge_graph_entities",
                    error=f"Entity extraction failed: {str(e)}"
                )
    
    async def _extract_relationships(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract relationships as edges with labels and weights."""
        if not field_names:
            return
            
        logger.debug(f"Extracting relationship fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Extract relationships from text and structured data
                relationships = await self._identify_relationships_from_sources(context, field_name, field_spec)
                
                # Calculate relationship weights and confidence
                weighted_relationships = await self._weight_relationships(relationships, context)
                
                yield FieldResult(
                    field_name=field_name,
                    data=weighted_relationships,
                    confidence=self._calculate_relationship_confidence(weighted_relationships),
                    source="knowledge_graph_relationships",
                    metadata={
                        'relationship_count': len(weighted_relationships),
                        'relationship_types': list(set(r.get('type', 'UNKNOWN') for r in weighted_relationships))
                    }
                )
                
            except Exception as e:
                logger.error(f"Relationship extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=[],
                    confidence=0.0,
                    source="knowledge_graph_relationships",
                    error=f"Relationship extraction failed: {str(e)}"
                )
    
    async def _extract_hierarchies(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract hierarchical relationships and structures."""
        if not field_names:
            return
            
        logger.debug(f"Extracting hierarchy fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Identify hierarchical structures
                hierarchies = await self._identify_hierarchical_structures(context, field_name, field_spec)
                
                yield FieldResult(
                    field_name=field_name,
                    data=hierarchies,
                    confidence=self._calculate_hierarchy_confidence(hierarchies),
                    source="knowledge_graph_hierarchies",
                    metadata={
                        'hierarchy_count': len(hierarchies),
                        'max_depth': max((h.get('depth', 0) for h in hierarchies), default=0)
                    }
                )
                
            except Exception as e:
                logger.error(f"Hierarchy extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=[],
                    confidence=0.0,
                    source="knowledge_graph_hierarchies",
                    error=f"Hierarchy extraction failed: {str(e)}"
                )
    
    async def _extract_associations(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract associative relationships and similarity clusters."""
        if not field_names:
            return
            
        logger.debug(f"Extracting association fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            try:
                # Identify associative relationships
                associations = await self._identify_associations(context, field_name, field_spec)
                
                yield FieldResult(
                    field_name=field_name,
                    data=associations,
                    confidence=self._calculate_association_confidence(associations),
                    source="knowledge_graph_associations",
                    metadata={
                        'association_count': len(associations),
                        'cluster_count': len(set(a.get('cluster_id') for a in associations if a.get('cluster_id')))
                    }
                )
                
            except Exception as e:
                logger.error(f"Association extraction failed for {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=[],
                    confidence=0.0,
                    source="knowledge_graph_associations",
                    error=f"Association extraction failed: {str(e)}"
                )
    
    async def _identify_entities_from_sources(
        self, 
        context: ExtractionContext, 
        field_name: str, 
        field_spec: Any
    ) -> List[Dict[str, Any]]:
        """Identify entities from all available data sources."""
        
        # Build entity extraction prompt
        prompt = f"""
        Extract entities for knowledge graph construction from the provided data sources.
        
        Field: {field_name}
        Context: {context.instructions or 'General knowledge graph extraction'}
        Sector: {context.sector}
        
        Identify distinct entities that should be represented as nodes in a knowledge graph.
        For each entity, provide:
        1. Name/identifier
        2. Type (from: {', '.join(self.ENTITY_TYPES)})
        3. Key properties
        4. Source confidence
        
        Return as JSON array of entity objects.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            entities = json.loads(response) if response.strip().startswith('[') else []
            
            # Validate and normalize entity structure
            normalized_entities = []
            for entity in entities:
                if isinstance(entity, dict) and 'name' in entity:
                    normalized_entity = {
                        'id': entity.get('name', '').replace(' ', '_').lower(),
                        'name': entity.get('name', ''),
                        'type': entity.get('type', 'CONCEPT'),
                        'properties': entity.get('properties', {}),
                        'confidence': entity.get('confidence', 0.7)
                    }
                    normalized_entities.append(normalized_entity)
            
            return normalized_entities
            
        except Exception as e:
            logger.error(f"Entity identification failed: {e}")
            return []
    
    async def _enrich_entities(
        self, 
        entities: List[Dict[str, Any]], 
        context: ExtractionContext
    ) -> List[Dict[str, Any]]:
        """Enrich entities with additional properties and type refinement."""
        
        enriched_entities = []
        
        for entity in entities:
            # Build enrichment prompt
            prompt = f"""
            Enrich the following entity with additional properties and refined type classification:
            
            Entity: {entity['name']}
            Current Type: {entity['type']}
            Current Properties: {entity.get('properties', {})}
            Context: {context.sector} domain
            
            Provide:
            1. Refined entity type (most specific applicable)
            2. Additional relevant properties
            3. Aliases or alternative names
            4. Domain-specific attributes
            
            Return as JSON object with enhanced entity information.
            """
            
            try:
                response = await self.llm_provider.generate(prompt)
                enrichment = json.loads(response) if response.strip().startswith('{') else {}
                
                # Merge enrichment with original entity
                enriched_entity = entity.copy()
                enriched_entity.update({
                    'type': enrichment.get('type', entity['type']),
                    'properties': {**entity.get('properties', {}), **enrichment.get('properties', {})},
                    'aliases': enrichment.get('aliases', []),
                    'domain_attributes': enrichment.get('domain_attributes', {})
                })
                
                enriched_entities.append(enriched_entity)
                
            except Exception as e:
                logger.warning(f"Entity enrichment failed for {entity['name']}: {e}")
                enriched_entities.append(entity)
        
        return enriched_entities
    
    async def _identify_relationships_from_sources(
        self, 
        context: ExtractionContext, 
        field_name: str, 
        field_spec: Any
    ) -> List[Dict[str, Any]]:
        """Identify relationships between entities from data sources."""
        
        prompt = f"""
        Extract relationships for knowledge graph construction from the provided data sources.
        
        Field: {field_name}
        Context: {context.instructions or 'General relationship extraction'}
        Sector: {context.sector}
        
        Identify relationships between entities that should be represented as edges.
        For each relationship, provide:
        1. Source entity
        2. Target entity  
        3. Relationship type (from: {', '.join(self.RELATIONSHIP_TYPES)})
        4. Relationship properties
        5. Confidence score
        
        Return as JSON array of relationship objects.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            relationships = json.loads(response) if response.strip().startswith('[') else []
            
            # Validate and normalize relationship structure
            normalized_relationships = []
            for rel in relationships:
                if isinstance(rel, dict) and all(k in rel for k in ['source', 'target', 'type']):
                    normalized_rel = {
                        'id': f"{rel['source']}_{rel['type']}_{rel['target']}".replace(' ', '_').lower(),
                        'source': rel['source'],
                        'target': rel['target'],
                        'type': rel['type'],
                        'properties': rel.get('properties', {}),
                        'confidence': rel.get('confidence', 0.6),
                        'weight': rel.get('weight', 1.0)
                    }
                    normalized_relationships.append(normalized_rel)
            
            return normalized_relationships
            
        except Exception as e:
            logger.error(f"Relationship identification failed: {e}")
            return []
    
    async def _weight_relationships(
        self, 
        relationships: List[Dict[str, Any]], 
        context: ExtractionContext
    ) -> List[Dict[str, Any]]:
        """Calculate weights for relationships based on strength and evidence."""
        
        weighted_relationships = []
        
        for rel in relationships:
            # Calculate weight based on relationship type and evidence
            base_weight = {
                'WORKS_FOR': 0.9,
                'PART_OF': 0.8,
                'MANAGES': 0.8,
                'CREATES': 0.7,
                'USES': 0.6,
                'RELATED_TO': 0.5
            }.get(rel['type'], 0.5)
            
            # Adjust weight based on confidence and properties
            confidence_factor = rel.get('confidence', 0.6)
            property_factor = min(len(rel.get('properties', {})) * 0.1, 0.3)
            
            final_weight = min(base_weight * confidence_factor + property_factor, 1.0)
            
            weighted_rel = rel.copy()
            weighted_rel['weight'] = final_weight
            weighted_relationships.append(weighted_rel)
        
        return weighted_relationships
    
    async def _identify_hierarchical_structures(
        self, 
        context: ExtractionContext, 
        field_name: str, 
        field_spec: Any
    ) -> List[Dict[str, Any]]:
        """Identify hierarchical relationships and tree structures."""
        
        prompt = f"""
        Identify hierarchical structures and parent-child relationships from the data sources.
        
        Field: {field_name}
        Context: {context.instructions or 'Hierarchical structure extraction'}
        
        Look for:
        1. Organizational hierarchies
        2. Taxonomic relationships
        3. Part-whole relationships
        4. Containment structures
        
        For each hierarchy, provide:
        1. Root entity
        2. Child entities
        3. Hierarchy type
        4. Depth level
        
        Return as JSON array of hierarchy objects.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            hierarchies = json.loads(response) if response.strip().startswith('[') else []
            
            # Normalize hierarchy structure
            normalized_hierarchies = []
            for hierarchy in hierarchies:
                if isinstance(hierarchy, dict):
                    normalized_hierarchy = {
                        'root': hierarchy.get('root', ''),
                        'children': hierarchy.get('children', []),
                        'type': hierarchy.get('type', 'HIERARCHY'),
                        'depth': hierarchy.get('depth', 1),
                        'properties': hierarchy.get('properties', {})
                    }
                    normalized_hierarchies.append(normalized_hierarchy)
            
            return normalized_hierarchies
            
        except Exception as e:
            logger.error(f"Hierarchy identification failed: {e}")
            return []
    
    async def _identify_associations(
        self, 
        context: ExtractionContext, 
        field_name: str, 
        field_spec: Any
    ) -> List[Dict[str, Any]]:
        """Identify associative relationships and similarity clusters."""
        
        prompt = f"""
        Identify associative relationships and similarity clusters from the data sources.
        
        Field: {field_name}
        Context: {context.instructions or 'Association extraction'}
        
        Look for:
        1. Similar entities that should be grouped
        2. Entities with shared characteristics
        3. Collaborative relationships
        4. Thematic clusters
        
        For each association, provide:
        1. Associated entities
        2. Association type
        3. Similarity score
        4. Cluster identifier
        
        Return as JSON array of association objects.
        """
        
        try:
            response = await self.llm_provider.generate(prompt)
            associations = json.loads(response) if response.strip().startswith('[') else []
            
            # Normalize association structure
            normalized_associations = []
            for assoc in associations:
                if isinstance(assoc, dict):
                    normalized_assoc = {
                        'entities': assoc.get('entities', []),
                        'type': assoc.get('type', 'SIMILAR_TO'),
                        'similarity_score': assoc.get('similarity_score', 0.5),
                        'cluster_id': assoc.get('cluster_id', ''),
                        'properties': assoc.get('properties', {})
                    }
                    normalized_associations.append(normalized_assoc)
            
            return normalized_associations
            
        except Exception as e:
            logger.error(f"Association identification failed: {e}")
            return []
    
    def _calculate_entity_confidence(self, entities: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence for entity extraction."""
        if not entities:
            return 0.0
        
        # Average individual entity confidences
        individual_confidences = [e.get('confidence', 0.5) for e in entities]
        avg_confidence = sum(individual_confidences) / len(individual_confidences)
        
        # Bonus for entity diversity
        entity_types = set(e.get('type', 'UNKNOWN') for e in entities)
        diversity_bonus = min(len(entity_types) * 0.05, 0.2)
        
        return min(avg_confidence + diversity_bonus, 1.0)
    
    def _calculate_relationship_confidence(self, relationships: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence for relationship extraction."""
        if not relationships:
            return 0.0
        
        # Average individual relationship confidences
        individual_confidences = [r.get('confidence', 0.5) for r in relationships]
        avg_confidence = sum(individual_confidences) / len(individual_confidences)
        
        # Bonus for relationship diversity
        rel_types = set(r.get('type', 'UNKNOWN') for r in relationships)
        diversity_bonus = min(len(rel_types) * 0.05, 0.15)
        
        return min(avg_confidence + diversity_bonus, 1.0)
    
    def _calculate_hierarchy_confidence(self, hierarchies: List[Dict[str, Any]]) -> float:
        """Calculate confidence for hierarchical structure extraction."""
        if not hierarchies:
            return 0.0
        
        # Base confidence for hierarchies is typically high when found
        base_confidence = 0.8
        
        # Adjust based on hierarchy completeness
        avg_depth = sum(h.get('depth', 1) for h in hierarchies) / len(hierarchies)
        depth_bonus = min(avg_depth * 0.05, 0.15)
        
        return min(base_confidence + depth_bonus, 1.0)
    
    def _calculate_association_confidence(self, associations: List[Dict[str, Any]]) -> float:
        """Calculate confidence for associative relationship extraction."""
        if not associations:
            return 0.0
        
        # Average similarity scores as confidence indicator
        similarity_scores = [a.get('similarity_score', 0.5) for a in associations]
        avg_similarity = sum(similarity_scores) / len(similarity_scores)
        
        # Associations are generally less certain than direct relationships
        return min(avg_similarity * 0.8, 0.9)