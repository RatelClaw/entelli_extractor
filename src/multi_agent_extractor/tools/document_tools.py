"""
Document parsing and classification tools for unstructured data processing.

Requirements: 5.1, 5.2, 5.3
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

from ..models.agent_models import Document, DocumentType
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class DocumentParserTool:
    """
    Tool for parsing documents (PDF, DOCX) and extracting text content.
    
    Requirements: 5.1
    """
    
    def __init__(self):
        """Initialize the document parser."""
        if PyPDF2 is None:
            logger.warning("PyPDF2 not installed. PDF parsing will not be available.")
        if DocxDocument is None:
            logger.warning("python-docx not installed. DOCX parsing will not be available.")
    
    def parse(self, file_path: str) -> Document:
        """
        Parse a document and extract its content.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Document object with extracted content
            
        Raises:
            ValueError: If file type is not supported or file doesn't exist
        """
        if not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")
        
        # Determine document type
        doc_type = self._detect_document_type(file_path)
        
        # Parse based on type
        if doc_type == DocumentType.PDF:
            content, metadata = self._parse_pdf(file_path)
        elif doc_type == DocumentType.DOCX:
            content, metadata = self._parse_docx(file_path)
        elif doc_type == DocumentType.TXT:
            content, metadata = self._parse_txt(file_path)
        else:
            raise ValueError(f"Unsupported document type: {doc_type}")
        
        return Document(
            path=file_path,
            content=content,
            doc_type=doc_type,
            metadata=metadata
        )
    
    def _detect_document_type(self, file_path: str) -> DocumentType:
        """Detect document type from file extension."""
        ext = Path(file_path).suffix.lower()
        
        if ext == '.pdf':
            return DocumentType.PDF
        elif ext in ['.docx', '.doc']:
            return DocumentType.DOCX
        elif ext == '.txt':
            return DocumentType.TXT
        else:
            return DocumentType.UNKNOWN
    
    def _parse_pdf(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """
        Parse PDF file and extract text content.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (content, metadata)
        """
        if PyPDF2 is None:
            raise ImportError("PyPDF2 is required for PDF parsing. Install with: pip install PyPDF2")
        
        content_parts = []
        metadata = {}
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Extract metadata
                metadata['page_count'] = len(pdf_reader.pages)
                if pdf_reader.metadata:
                    metadata['title'] = pdf_reader.metadata.get('/Title', '')
                    metadata['author'] = pdf_reader.metadata.get('/Author', '')
                    metadata['subject'] = pdf_reader.metadata.get('/Subject', '')
                
                # Extract text from all pages
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        text = page.extract_text()
                        if text.strip():
                            content_parts.append(f"[Page {page_num + 1}]\n{text}")
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                        continue
        
        except Exception as e:
            logger.error(f"Failed to parse PDF {file_path}: {e}")
            raise ValueError(f"Failed to parse PDF: {e}")
        
        content = "\n\n".join(content_parts)
        return content, metadata
    
    def _parse_docx(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """
        Parse DOCX file and extract text content.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Tuple of (content, metadata)
        """
        if DocxDocument is None:
            raise ImportError("python-docx is required for DOCX parsing. Install with: pip install python-docx")
        
        content_parts = []
        metadata = {}
        
        try:
            doc = DocxDocument(file_path)
            
            # Extract metadata
            metadata['paragraph_count'] = len(doc.paragraphs)
            metadata['section_count'] = len(doc.sections)
            
            # Try to get core properties
            try:
                core_props = doc.core_properties
                metadata['title'] = core_props.title or ''
                metadata['author'] = core_props.author or ''
                metadata['subject'] = core_props.subject or ''
            except Exception:
                pass
            
            # Extract text from paragraphs
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    content_parts.append(text)
            
            # Extract text from tables
            for table in doc.tables:
                table_text = self._extract_table_text(table)
                if table_text:
                    content_parts.append(f"[Table]\n{table_text}")
        
        except Exception as e:
            logger.error(f"Failed to parse DOCX {file_path}: {e}")
            raise ValueError(f"Failed to parse DOCX: {e}")
        
        content = "\n\n".join(content_parts)
        return content, metadata
    
    def _extract_table_text(self, table: Any) -> str:
        """Extract text from a DOCX table."""
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(" | ".join(cells))
        return "\n".join(rows)
    
    def _parse_txt(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """
        Parse plain text file.
        
        Args:
            file_path: Path to text file
            
        Returns:
            Tuple of (content, metadata)
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            metadata = {
                'line_count': len(content.split('\n')),
                'char_count': len(content)
            }
            
            return content, metadata
        
        except Exception as e:
            logger.error(f"Failed to parse text file {file_path}: {e}")
            raise ValueError(f"Failed to parse text file: {e}")


class DocumentClassifierTool:
    """
    Tool for classifying document structure (tables, sections, lists).
    
    Requirements: 5.2
    """
    
    def classify(self, document: Document) -> Dict[str, Any]:
        """
        Classify document structure and identify key elements.
        
        Args:
            document: Document to classify
            
        Returns:
            Dictionary with structure classification
        """
        content = document.content
        
        classification = {
            'has_tables': self._detect_tables(content),
            'has_lists': self._detect_lists(content),
            'has_sections': self._detect_sections(content),
            'structure_type': 'unknown',
            'key_patterns': []
        }
        
        # Determine overall structure type
        if classification['has_tables']:
            classification['structure_type'] = 'tabular'
            classification['key_patterns'].append('tables')
        
        if classification['has_sections']:
            if classification['structure_type'] == 'unknown':
                classification['structure_type'] = 'sectioned'
            classification['key_patterns'].append('sections')
        
        if classification['has_lists']:
            classification['key_patterns'].append('lists')
        
        if classification['structure_type'] == 'unknown':
            classification['structure_type'] = 'narrative'
        
        # Extract additional patterns
        classification['has_dates'] = self._detect_dates(content)
        classification['has_numbers'] = self._detect_numbers(content)
        classification['has_emails'] = self._detect_emails(content)
        classification['has_urls'] = self._detect_urls(content)
        
        return classification
    
    def _detect_tables(self, content: str) -> bool:
        """Detect if content contains table structures."""
        # Look for table markers or pipe-separated values
        table_patterns = [
            r'\[Table\]',
            r'\|.*\|.*\|',  # Pipe-separated
            r'\t.*\t.*\t',  # Tab-separated
        ]
        
        for pattern in table_patterns:
            if re.search(pattern, content):
                return True
        
        return False
    
    def _detect_lists(self, content: str) -> bool:
        """Detect if content contains list structures."""
        # Look for bullet points, numbered lists
        list_patterns = [
            r'^\s*[-•*]\s+',  # Bullet points
            r'^\s*\d+\.\s+',  # Numbered lists
            r'^\s*[a-z]\)\s+',  # Lettered lists
        ]
        
        for pattern in list_patterns:
            if re.search(pattern, content, re.MULTILINE):
                return True
        
        return False
    
    def _detect_sections(self, content: str) -> bool:
        """Detect if content has clear section headers."""
        # Look for section markers
        section_patterns = [
            r'^[A-Z][A-Za-z\s]+:',  # "Section Name:"
            r'^\d+\.\s+[A-Z]',  # "1. Section"
            r'^#{1,6}\s+',  # Markdown headers
        ]
        
        section_count = 0
        for pattern in section_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            section_count += len(matches)
        
        return section_count >= 2
    
    def _detect_dates(self, content: str) -> bool:
        """Detect if content contains date patterns."""
        date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{2,4}',
            r'\d{4}-\d{2}-\d{2}',
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}',
        ]
        
        for pattern in date_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        
        return False
    
    def _detect_numbers(self, content: str) -> bool:
        """Detect if content contains numerical data."""
        # Look for numbers (excluding dates)
        number_pattern = r'\b\d+\.?\d*\b'
        matches = re.findall(number_pattern, content)
        return len(matches) > 10  # Arbitrary threshold
    
    def _detect_emails(self, content: str) -> bool:
        """Detect if content contains email addresses."""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return bool(re.search(email_pattern, content))
    
    def _detect_urls(self, content: str) -> bool:
        """Detect if content contains URLs."""
        url_pattern = r'https?://[^\s]+'
        return bool(re.search(url_pattern, content))


class RelevanceRankerTool:
    """
    Tool for ranking documents by relevance to user intent using vector similarity.
    
    Requirements: 5.3
    """
    
    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the relevance ranker.
        
        Args:
            llm_provider: LLM provider for generating embeddings
        """
        self.llm_provider = llm_provider
    
    async def rank_documents(
        self,
        documents: List[Document],
        intent: str,
        top_k: Optional[int] = None
    ) -> List[Document]:
        """
        Rank documents by relevance to user intent.
        
        Args:
            documents: List of documents to rank
            intent: User intent description
            top_k: Optional limit on number of documents to return
            
        Returns:
            List of documents sorted by relevance (highest first)
        """
        if not documents:
            return []
        
        # Generate embedding for intent
        intent_embedding = await self.llm_provider.embed(intent)
        
        # Generate embeddings for each document and compute similarity
        ranked_docs = []
        for doc in documents:
            # Use first 1000 characters for embedding to avoid token limits
            doc_text = doc.content[:1000]
            doc_embedding = await self.llm_provider.embed(doc_text)
            
            # Compute cosine similarity
            similarity = self._cosine_similarity(intent_embedding, doc_embedding)
            
            # Create new document with relevance score
            ranked_doc = doc.model_copy()
            ranked_doc.relevance_score = similarity
            ranked_docs.append(ranked_doc)
        
        # Sort by relevance score (descending)
        ranked_docs.sort(key=lambda d: d.relevance_score or 0, reverse=True)
        
        # Return top_k if specified
        if top_k:
            return ranked_docs[:top_k]
        
        return ranked_docs
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Compute cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity score (0 to 1)
        """
        if len(vec1) != len(vec2):
            raise ValueError("Vectors must have the same length")
        
        # Compute dot product
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        
        # Compute magnitudes
        mag1 = sum(a * a for a in vec1) ** 0.5
        mag2 = sum(b * b for b in vec2) ** 0.5
        
        # Avoid division by zero
        if mag1 == 0 or mag2 == 0:
            return 0.0
        
        # Compute cosine similarity
        similarity = dot_product / (mag1 * mag2)
        
        # Normalize to 0-1 range (cosine similarity is -1 to 1)
        return (similarity + 1) / 2
