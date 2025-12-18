"""
Document parser supporting multiple formats (PDF, DOCX, TXT, Markdown).

This module provides unified parsing interface for different document types
with intelligent content extraction and structure analysis.
"""

import asyncio
import logging
import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

from ..core.models import ExtractionContext, UnstructuredSource, ChatSource, SourceType
from .models import ParsedDocument, DocumentType, DocumentStructure
from .entity_extractor import EntityExtractor, ChatDataProcessor

logger = logging.getLogger(__name__)


class DocumentParser:
    """
    Unified document parser supporting multiple formats.
    
    Supports:
    - PDF files (using PyPDF2 or pdfplumber)
    - DOCX files (using python-docx)
    - TXT files (direct reading)
    - Markdown files (with structure parsing)
    - Chat data (JSON conversations and logs)
    """
    
    def __init__(self, entity_extractor: Optional[EntityExtractor] = None):
        """Initialize document parser with format handlers."""
        self._parsers = {
            DocumentType.PDF: self._parse_pdf,
            DocumentType.DOCX: self._parse_docx,
            DocumentType.TXT: self._parse_txt,
            DocumentType.MARKDOWN: self._parse_markdown,
        }
        self.entity_extractor = entity_extractor
        self.chat_processor = ChatDataProcessor(entity_extractor) if entity_extractor else None
    
    async def parse(
        self,
        source: UnstructuredSource,
        context: ExtractionContext
    ) -> ParsedDocument:
        """
        Parse document from source with format detection.
        
        Args:
            source: Unstructured document source
            context: Extraction context
            
        Returns:
            ParsedDocument: Parsed document with content and structure
        """
        # Determine document type
        doc_type = self._get_document_type(source)
        
        # Get parser for document type
        parser_func = self._parsers.get(doc_type)
        if not parser_func:
            raise ValueError(f"Unsupported document type: {doc_type}")
        
        logger.info(f"Parsing {doc_type} document: {source.file_path}")
        
        # Parse document
        content, structure, metadata = await parser_func(source.file_path, source.processing_hint)
        
        # Get file size
        file_size = os.path.getsize(source.file_path)
        
        # Create parsed document
        return ParsedDocument(
            document_id=str(uuid.uuid4()),
            name=Path(source.file_path).name,
            content=content,
            size=file_size,
            document_type=doc_type,
            structure=structure,
            metadata={
                **metadata,
                "source_id": source.source_id,
                "processing_hint": source.processing_hint,
                "file_path": source.file_path,
            }
        )
    
    def _get_document_type(self, source: UnstructuredSource) -> DocumentType:
        """Determine document type from source."""
        type_mapping = {
            SourceType.PDF: DocumentType.PDF,
            SourceType.DOCX: DocumentType.DOCX,
            SourceType.TXT: DocumentType.TXT,
            SourceType.MARKDOWN: DocumentType.MARKDOWN,
        }
        
        doc_type = type_mapping.get(source.source_type)
        if not doc_type:
            # Fallback to file extension
            ext = Path(source.file_path).suffix.lower()
            ext_mapping = {
                ".pdf": DocumentType.PDF,
                ".docx": DocumentType.DOCX,
                ".doc": DocumentType.DOCX,
                ".txt": DocumentType.TXT,
                ".md": DocumentType.MARKDOWN,
                ".markdown": DocumentType.MARKDOWN,
            }
            doc_type = ext_mapping.get(ext, DocumentType.TXT)
        
        return doc_type
    
    async def _parse_pdf(
        self,
        file_path: str,
        processing_hint: Optional[str] = None
    ) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse PDF document."""
        try:
            # Try to import PDF parsing libraries
            try:
                import PyPDF2
                return await self._parse_pdf_pypdf2(file_path)
            except ImportError:
                try:
                    import pdfplumber
                    return await self._parse_pdf_pdfplumber(file_path)
                except ImportError:
                    # Fallback to basic text extraction
                    logger.warning("No PDF parsing library available, using basic extraction")
                    return await self._parse_pdf_basic(file_path)
                    
        except Exception as e:
            logger.error(f"PDF parsing failed: {e}")
            raise ValueError(f"Failed to parse PDF: {e}")
    
    async def _parse_pdf_pypdf2(self, file_path: str) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse PDF using PyPDF2."""
        import PyPDF2
        
        content_parts = []
        metadata = {}
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Extract metadata
            if pdf_reader.metadata:
                metadata.update({
                    "title": pdf_reader.metadata.get("/Title", ""),
                    "author": pdf_reader.metadata.get("/Author", ""),
                    "subject": pdf_reader.metadata.get("/Subject", ""),
                    "creator": pdf_reader.metadata.get("/Creator", ""),
                })
            
            # Extract text from all pages
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text.strip():
                        content_parts.append(f"--- Page {page_num + 1} ---\n{page_text}")
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
        
        content = "\n\n".join(content_parts)
        structure = DocumentStructure(
            sections=[{"type": "page", "content": part} for part in content_parts],
            metadata=metadata
        )
        
        return content, structure, metadata
    
    async def _parse_pdf_pdfplumber(self, file_path: str) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse PDF using pdfplumber (better table extraction)."""
        import pdfplumber
        
        content_parts = []
        tables = []
        metadata = {}
        
        with pdfplumber.open(file_path) as pdf:
            # Extract metadata
            if pdf.metadata:
                metadata.update(pdf.metadata)
            
            # Extract content from all pages
            for page_num, page in enumerate(pdf.pages):
                try:
                    # Extract text
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        content_parts.append(f"--- Page {page_num + 1} ---\n{page_text}")
                    
                    # Extract tables
                    page_tables = page.extract_tables()
                    for table_idx, table in enumerate(page_tables):
                        if table:
                            tables.append({
                                "page": page_num + 1,
                                "table_index": table_idx,
                                "data": table
                            })
                            
                except Exception as e:
                    logger.warning(f"Failed to extract content from page {page_num + 1}: {e}")
        
        content = "\n\n".join(content_parts)
        structure = DocumentStructure(
            sections=[{"type": "page", "content": part} for part in content_parts],
            tables=tables,
            metadata=metadata
        )
        
        return content, structure, metadata
    
    async def _parse_pdf_basic(self, file_path: str) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Basic PDF parsing fallback."""
        # This is a placeholder - in production, you might use other libraries
        # or external services for PDF parsing
        content = f"[PDF content from {file_path} - parsing library not available]"
        structure = DocumentStructure()
        metadata = {"parser": "basic_fallback"}
        
        return content, structure, metadata
    
    async def _parse_docx(
        self,
        file_path: str,
        processing_hint: Optional[str] = None
    ) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse DOCX document."""
        try:
            import docx
            
            doc = docx.Document(file_path)
            
            # Extract paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)
            
            # Extract tables
            tables = []
            for table_idx, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells]
                    table_data.append(row_data)
                tables.append({
                    "table_index": table_idx,
                    "data": table_data
                })
            
            # Combine content
            content = "\n\n".join(paragraphs)
            
            # Extract metadata
            metadata = {
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "subject": doc.core_properties.subject or "",
                "created": str(doc.core_properties.created) if doc.core_properties.created else "",
                "modified": str(doc.core_properties.modified) if doc.core_properties.modified else "",
            }
            
            structure = DocumentStructure(
                sections=[{"type": "paragraph", "content": para} for para in paragraphs],
                tables=tables,
                metadata=metadata
            )
            
            return content, structure, metadata
            
        except ImportError:
            logger.error("python-docx library not available for DOCX parsing")
            raise ValueError("DOCX parsing requires python-docx library")
        except Exception as e:
            logger.error(f"DOCX parsing failed: {e}")
            raise ValueError(f"Failed to parse DOCX: {e}")
    
    async def _parse_txt(
        self,
        file_path: str,
        processing_hint: Optional[str] = None
    ) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse plain text document."""
        try:
            # Try different encodings
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            content = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                raise ValueError("Could not decode text file with any supported encoding")
            
            # Simple structure analysis
            lines = content.split('\n')
            paragraphs = []
            current_paragraph = []
            
            for line in lines:
                line = line.strip()
                if line:
                    current_paragraph.append(line)
                else:
                    if current_paragraph:
                        paragraphs.append(' '.join(current_paragraph))
                        current_paragraph = []
            
            # Add final paragraph if exists
            if current_paragraph:
                paragraphs.append(' '.join(current_paragraph))
            
            structure = DocumentStructure(
                sections=[{"type": "paragraph", "content": para} for para in paragraphs]
            )
            
            metadata = {
                "encoding": encoding,
                "line_count": len(lines),
                "paragraph_count": len(paragraphs)
            }
            
            return content, structure, metadata
            
        except Exception as e:
            logger.error(f"TXT parsing failed: {e}")
            raise ValueError(f"Failed to parse TXT: {e}")
    
    async def _parse_markdown(
        self,
        file_path: str,
        processing_hint: Optional[str] = None
    ) -> tuple[str, DocumentStructure, Dict[str, Any]]:
        """Parse Markdown document with structure analysis."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Basic markdown structure parsing
            lines = content.split('\n')
            sections = []
            headers = []
            current_section = []
            current_header_level = 0
            
            for line in lines:
                line_stripped = line.strip()
                
                # Check for headers
                if line_stripped.startswith('#'):
                    # Save previous section
                    if current_section:
                        sections.append({
                            "type": "section",
                            "header_level": current_header_level,
                            "content": '\n'.join(current_section)
                        })
                        current_section = []
                    
                    # Parse header
                    header_level = len(line_stripped) - len(line_stripped.lstrip('#'))
                    header_text = line_stripped.lstrip('#').strip()
                    headers.append(header_text)
                    current_header_level = header_level
                    current_section.append(line)
                else:
                    current_section.append(line)
            
            # Add final section
            if current_section:
                sections.append({
                    "type": "section",
                    "header_level": current_header_level,
                    "content": '\n'.join(current_section)
                })
            
            structure = DocumentStructure(
                sections=sections,
                headers=headers
            )
            
            metadata = {
                "format": "markdown",
                "header_count": len(headers),
                "section_count": len(sections)
            }
            
            return content, structure, metadata
            
        except Exception as e:
            logger.error(f"Markdown parsing failed: {e}")
            raise ValueError(f"Failed to parse Markdown: {e}")
    
    async def parse_chat_data(
        self,
        source: ChatSource,
        context: ExtractionContext
    ) -> ParsedDocument:
        """
        Parse chat data source.
        
        Args:
            source: Chat data source
            context: Extraction context
            
        Returns:
            ParsedDocument: Parsed chat data as document
        """
        logger.info(f"Parsing chat data: {source.source_id}")
        
        try:
            # Process chat data if processor is available
            if self.chat_processor:
                processed_data = await self.chat_processor.process_chat_data(
                    source.data, context
                )
            else:
                processed_data = {"messages": source.data, "entities": []}
            
            # Convert chat data to text content
            content_parts = []
            for i, message in enumerate(source.data):
                # Extract text from message
                text_content = self._extract_text_from_chat_message(message)
                if text_content:
                    sender = message.get("sender", message.get("user", f"User{i}"))
                    timestamp = message.get("timestamp", "")
                    content_parts.append(f"[{timestamp}] {sender}: {text_content}")
            
            content = "\n".join(content_parts)
            
            # Create document structure
            structure = DocumentStructure(
                sections=[
                    {
                        "type": "chat_message",
                        "content": part,
                        "index": i
                    }
                    for i, part in enumerate(content_parts)
                ],
                metadata={
                    "message_count": len(source.data),
                    "processed_data": processed_data
                }
            )
            
            # Calculate size
            content_size = len(content.encode('utf-8'))
            
            return ParsedDocument(
                document_id=str(uuid.uuid4()),
                name=f"chat_{source.source_id}",
                content=content,
                size=content_size,
                document_type=DocumentType.TXT,  # Treat as text for processing
                structure=structure,
                metadata={
                    "source_id": source.source_id,
                    "source_type": source.source_type.value,
                    "format_hint": source.format_hint,
                    "original_message_count": len(source.data),
                    "processed_data": processed_data
                }
            )
            
        except Exception as e:
            logger.error(f"Chat data parsing failed: {e}")
            raise ValueError(f"Failed to parse chat data: {e}")
    
    def _extract_text_from_chat_message(self, message: Dict[str, Any]) -> str:
        """Extract text content from a chat message."""
        # Common text fields in chat messages
        text_fields = ["text", "content", "message", "body", "msg"]
        
        for field in text_fields:
            if field in message and isinstance(message[field], str):
                return message[field]
        
        # If no direct text field, try to concatenate string values
        text_parts = []
        for key, value in message.items():
            if isinstance(value, str) and len(value) > 0 and key not in ["timestamp", "id", "user_id"]:
                text_parts.append(value)
        
        return " ".join(text_parts) if text_parts else ""