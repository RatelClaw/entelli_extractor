"""
Data models for unstructured document processing.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Supported document types."""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "markdown"


class ChunkType(str, Enum):
    """Types of document chunks."""
    PARAGRAPH = "paragraph"
    SECTION = "section"
    TABLE = "table"
    LIST = "list"
    HEADER = "header"
    FOOTER = "footer"
    METADATA = "metadata"


class DocumentStructure(BaseModel):
    """Document structure information."""
    sections: List[Dict[str, Any]] = Field(default_factory=list, description="Document sections")
    tables: List[Dict[str, Any]] = Field(default_factory=list, description="Extracted tables")
    images: List[Dict[str, Any]] = Field(default_factory=list, description="Image references")
    headers: List[str] = Field(default_factory=list, description="Document headers")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Document metadata")


class DocumentChunk(BaseModel):
    """A chunk of document content."""
    chunk_id: str = Field(..., description="Unique chunk identifier")
    content: str = Field(..., description="Chunk text content")
    chunk_type: ChunkType = Field(..., description="Type of chunk")
    start_position: int = Field(..., description="Start position in document")
    end_position: int = Field(..., description="End position in document")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Chunk metadata")
    embedding: Optional[List[float]] = Field(None, description="Chunk embedding vector")
    parent_section: Optional[str] = Field(None, description="Parent section identifier")


class ParsedDocument(BaseModel):
    """Parsed document with content and metadata."""
    document_id: str = Field(..., description="Unique document identifier")
    name: str = Field(..., description="Document name")
    content: str = Field(..., description="Full document content")
    size: int = Field(..., description="Document size in bytes")
    document_type: DocumentType = Field(..., description="Type of document")
    structure: DocumentStructure = Field(..., description="Document structure")
    chunks: List[DocumentChunk] = Field(default_factory=list, description="Document chunks")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Document metadata")
    parsed_at: datetime = Field(default_factory=datetime.utcnow, description="Parse timestamp")


class ProcessingStrategy(BaseModel):
    """Document processing strategy configuration."""
    use_rag: bool = Field(..., description="Whether to use RAG processing")
    chunk_size: int = Field(default=1000, description="Target chunk size in characters")
    chunk_overlap: int = Field(default=200, description="Overlap between chunks")
    respect_boundaries: bool = Field(default=True, description="Respect content boundaries")
    extract_tables: bool = Field(default=True, description="Extract table content")
    extract_images: bool = Field(default=False, description="Extract image references")


class ExtractionTask(BaseModel):
    """Task for extracting specific field from document."""
    field_name: str = Field(..., description="Name of field to extract")
    field_description: str = Field(..., description="Description of what to extract")
    extraction_prompt: str = Field(..., description="LLM prompt for extraction")
    confidence_threshold: float = Field(default=0.7, description="Minimum confidence threshold")