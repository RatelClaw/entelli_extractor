"""
Intelligent document chunking strategy that respects content structure boundaries.

This module provides smart chunking that maintains semantic coherence while
optimizing for embedding and retrieval performance.
"""

import logging
import re
import uuid
from typing import List, Optional

from .models import DocumentChunk, ParsedDocument, ProcessingStrategy, ChunkType

logger = logging.getLogger(__name__)


class ChunkingStrategy:
    """
    Intelligent document chunking that respects content structure.
    
    Features:
    - Respects paragraph and section boundaries
    - Maintains semantic coherence
    - Configurable chunk size and overlap
    - Preserves document structure metadata
    """
    
    def __init__(self):
        """Initialize chunking strategy."""
        self.sentence_endings = re.compile(r'[.!?]+\s+')
        self.paragraph_separators = re.compile(r'\n\s*\n')
        self.section_headers = re.compile(r'^#+\s+.*$|^[A-Z][^a-z]*$', re.MULTILINE)
    
    async def chunk_document(
        self,
        document: ParsedDocument,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """
        Chunk document intelligently based on content structure.
        
        Args:
            document: Parsed document to chunk
            strategy: Processing strategy configuration
            
        Returns:
            List[DocumentChunk]: List of document chunks
        """
        logger.info(
            f"Chunking document {document.name} "
            f"(size: {len(document.content)} chars, "
            f"target chunk size: {strategy.chunk_size})"
        )
        
        if strategy.respect_boundaries:
            chunks = await self._chunk_with_boundaries(document, strategy)
        else:
            chunks = await self._chunk_simple(document, strategy)
        
        logger.info(f"Created {len(chunks)} chunks for document {document.name}")
        return chunks
    
    async def _chunk_with_boundaries(
        self,
        document: ParsedDocument,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """Chunk document respecting content boundaries."""
        chunks = []
        
        # First, try to use document structure if available
        if document.structure.sections:
            chunks = await self._chunk_by_sections(document, strategy)
        else:
            # Fallback to paragraph-based chunking
            chunks = await self._chunk_by_paragraphs(document, strategy)
        
        # If chunks are too large, split them further
        final_chunks = []
        for chunk in chunks:
            if len(chunk.content) > strategy.chunk_size * 2:
                sub_chunks = await self._split_large_chunk(chunk, strategy)
                final_chunks.extend(sub_chunks)
            else:
                final_chunks.append(chunk)
        
        return final_chunks
    
    async def _chunk_by_sections(
        self,
        document: ParsedDocument,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """Chunk document by sections from structure."""
        chunks = []
        position = 0
        
        for section_idx, section in enumerate(document.structure.sections):
            section_content = section.get("content", "")
            if not section_content.strip():
                continue
            
            # Create chunk for section
            chunk = DocumentChunk(
                chunk_id=f"{document.document_id}_section_{section_idx}",
                content=section_content,
                chunk_type=ChunkType.SECTION,
                start_position=position,
                end_position=position + len(section_content),
                metadata={
                    "section_index": section_idx,
                    "section_type": section.get("type", "unknown"),
                    "document_id": document.document_id,
                    "document_name": document.name,
                },
                parent_section=f"section_{section_idx}"
            )
            
            chunks.append(chunk)
            position += len(section_content)
        
        return chunks
    
    async def _chunk_by_paragraphs(
        self,
        document: ParsedDocument,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """Chunk document by paragraphs."""
        # Split content into paragraphs
        paragraphs = self.paragraph_separators.split(document.content)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        chunks = []
        current_chunk_content = []
        current_chunk_size = 0
        position = 0
        chunk_idx = 0
        
        for para_idx, paragraph in enumerate(paragraphs):
            para_size = len(paragraph)
            
            # Check if adding this paragraph would exceed chunk size
            if (current_chunk_size + para_size > strategy.chunk_size and 
                current_chunk_content):
                
                # Create chunk from current content
                chunk_content = "\n\n".join(current_chunk_content)
                chunk = DocumentChunk(
                    chunk_id=f"{document.document_id}_chunk_{chunk_idx}",
                    content=chunk_content,
                    chunk_type=ChunkType.PARAGRAPH,
                    start_position=position - len(chunk_content),
                    end_position=position,
                    metadata={
                        "chunk_index": chunk_idx,
                        "paragraph_count": len(current_chunk_content),
                        "document_id": document.document_id,
                        "document_name": document.name,
                    }
                )
                chunks.append(chunk)
                
                # Handle overlap
                if strategy.chunk_overlap > 0 and current_chunk_content:
                    overlap_content = self._get_overlap_content(
                        current_chunk_content, strategy.chunk_overlap
                    )
                    current_chunk_content = overlap_content
                    current_chunk_size = sum(len(c) for c in overlap_content)
                else:
                    current_chunk_content = []
                    current_chunk_size = 0
                
                chunk_idx += 1
            
            # Add paragraph to current chunk
            current_chunk_content.append(paragraph)
            current_chunk_size += para_size
            position += para_size
        
        # Create final chunk if there's remaining content
        if current_chunk_content:
            chunk_content = "\n\n".join(current_chunk_content)
            chunk = DocumentChunk(
                chunk_id=f"{document.document_id}_chunk_{chunk_idx}",
                content=chunk_content,
                chunk_type=ChunkType.PARAGRAPH,
                start_position=position - len(chunk_content),
                end_position=position,
                metadata={
                    "chunk_index": chunk_idx,
                    "paragraph_count": len(current_chunk_content),
                    "document_id": document.document_id,
                    "document_name": document.name,
                }
            )
            chunks.append(chunk)
        
        return chunks
    
    async def _chunk_simple(
        self,
        document: ParsedDocument,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """Simple chunking without boundary respect."""
        content = document.content
        chunks = []
        position = 0
        chunk_idx = 0
        
        while position < len(content):
            # Calculate chunk end position
            end_pos = min(position + strategy.chunk_size, len(content))
            
            # Extract chunk content
            chunk_content = content[position:end_pos]
            
            # Create chunk
            chunk = DocumentChunk(
                chunk_id=f"{document.document_id}_simple_{chunk_idx}",
                content=chunk_content,
                chunk_type=ChunkType.PARAGRAPH,
                start_position=position,
                end_position=end_pos,
                metadata={
                    "chunk_index": chunk_idx,
                    "document_id": document.document_id,
                    "document_name": document.name,
                    "chunking_method": "simple"
                }
            )
            chunks.append(chunk)
            
            # Move position with overlap, ensuring we always advance
            overlap = min(strategy.chunk_overlap, strategy.chunk_size - 1)
            new_position = end_pos - overlap
            
            # Ensure we always make progress to avoid infinite loops
            if new_position <= position:
                new_position = position + max(1, strategy.chunk_size // 2)
            
            position = new_position
            chunk_idx += 1
        
        return chunks
    
    async def _split_large_chunk(
        self,
        chunk: DocumentChunk,
        strategy: ProcessingStrategy
    ) -> List[DocumentChunk]:
        """Split a chunk that's too large into smaller chunks."""
        content = chunk.content
        sub_chunks = []
        position = 0
        sub_idx = 0
        
        while position < len(content):
            # Calculate sub-chunk end position
            end_pos = min(position + strategy.chunk_size, len(content))
            
            # Try to find a good break point (sentence or paragraph boundary)
            if end_pos < len(content):
                # Look for sentence boundary within last 200 characters
                search_start = max(end_pos - 200, position)
                search_text = content[search_start:end_pos + 100]
                
                sentence_matches = list(self.sentence_endings.finditer(search_text))
                if sentence_matches:
                    # Use the last sentence boundary
                    last_match = sentence_matches[-1]
                    end_pos = search_start + last_match.end()
            
            # Extract sub-chunk content
            sub_chunk_content = content[position:end_pos].strip()
            
            if sub_chunk_content:
                # Create sub-chunk
                sub_chunk = DocumentChunk(
                    chunk_id=f"{chunk.chunk_id}_sub_{sub_idx}",
                    content=sub_chunk_content,
                    chunk_type=chunk.chunk_type,
                    start_position=chunk.start_position + position,
                    end_position=chunk.start_position + end_pos,
                    metadata={
                        **chunk.metadata,
                        "parent_chunk_id": chunk.chunk_id,
                        "sub_chunk_index": sub_idx,
                        "is_sub_chunk": True
                    },
                    parent_section=chunk.parent_section
                )
                sub_chunks.append(sub_chunk)
            
            # Move position with overlap, ensuring we always advance
            overlap = min(strategy.chunk_overlap, strategy.chunk_size - 1)
            new_position = end_pos - overlap
            
            # Ensure we always make progress to avoid infinite loops
            if new_position <= position:
                new_position = position + max(1, strategy.chunk_size // 2)
            
            position = new_position
            sub_idx += 1
        
        return sub_chunks
    
    def _get_overlap_content(
        self,
        content_parts: List[str],
        overlap_size: int
    ) -> List[str]:
        """Get overlap content from the end of current chunk."""
        if not content_parts:
            return []
        
        # Start from the last paragraph and work backwards
        overlap_content = []
        current_size = 0
        
        for part in reversed(content_parts):
            if current_size + len(part) <= overlap_size:
                overlap_content.insert(0, part)
                current_size += len(part)
            else:
                # Take partial content from this paragraph
                remaining_size = overlap_size - current_size
                if remaining_size > 50:  # Only if we can take meaningful content
                    partial_content = part[-remaining_size:].strip()
                    if partial_content:
                        overlap_content.insert(0, partial_content)
                break
        
        return overlap_content