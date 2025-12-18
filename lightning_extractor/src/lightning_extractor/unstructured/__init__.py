"""
Unstructured data processing module for the Lightning Data Extractor System.

This module provides lightning-fast processing of unstructured documents including
PDF, DOCX, TXT, and markdown files with intelligent chunking and RAG capabilities.
"""

from .processor import LightningUnstructuredProcessor
from .parser import DocumentParser
from .chunking import ChunkingStrategy
from .rag_engine import RAGEngine, VectorStore
from .entity_extractor import EntityExtractor, ChatDataProcessor, Entity, EntityType
from .models import ParsedDocument, DocumentChunk, DocumentStructure, ProcessingStrategy, DocumentType

__all__ = [
    "LightningUnstructuredProcessor",
    "DocumentParser", 
    "ChunkingStrategy",
    "RAGEngine",
    "VectorStore",
    "EntityExtractor",
    "ChatDataProcessor",
    "Entity",
    "EntityType",
    "ParsedDocument",
    "DocumentChunk",
    "DocumentStructure",
    "ProcessingStrategy",
    "DocumentType",
]