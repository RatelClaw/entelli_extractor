"""
Tests for core data models.
"""

import pytest
from lightning_extractor.core.models import (
    ExtractionRequest,
    ExtractionContext,
    DataSources,
    StructuredSource,
    UnstructuredSource,
    ChatSource,
    SourceType,
    ExtractionIntent,
    TargetSector,
)


def test_extraction_request_validation():
    """Test extraction request validation."""
    # Valid request
    request = ExtractionRequest(
        extraction_intent=ExtractionIntent.PERSONA,
        target_sector=TargetSector.FINANCE,
        desired_output_schema={"name": "string"},
        data_sources=DataSources(
            structured_sources=[
                StructuredSource(
                    source_id="test",
                    source_type=SourceType.CSV,
                    file_path="test.csv"
                )
            ]
        )
    )
    
    assert request.extraction_intent == ExtractionIntent.PERSONA
    assert request.target_sector == TargetSector.FINANCE
    assert request.request_id is not None  # Auto-generated


def test_data_sources_validation():
    """Test data sources validation."""
    # Should fail with no sources
    with pytest.raises(ValueError, match="At least one data source must be provided"):
        DataSources()


def test_structured_source_validation():
    """Test structured source validation."""
    # Valid structured source
    source = StructuredSource(
        source_id="test",
        source_type=SourceType.CSV,
        file_path="test.csv"
    )
    
    assert source.source_type == SourceType.CSV
    
    # Invalid source type for structured
    with pytest.raises(ValueError, match="Invalid structured source type"):
        StructuredSource(
            source_id="test",
            source_type=SourceType.PDF,  # PDF is not structured
            file_path="test.pdf"
        )


def test_unstructured_source_validation():
    """Test unstructured source validation."""
    # Valid unstructured source
    source = UnstructuredSource(
        source_id="test",
        source_type=SourceType.PDF,
        file_path="test.pdf"
    )
    
    assert source.source_type == SourceType.PDF
    
    # Invalid source type for unstructured
    with pytest.raises(ValueError, match="Invalid unstructured source type"):
        UnstructuredSource(
            source_id="test",
            source_type=SourceType.CSV,  # CSV is not unstructured
            file_path="test.csv"
        )


def test_chat_source_validation():
    """Test chat source validation."""
    # Valid chat source
    source = ChatSource(
        source_id="test",
        source_type=SourceType.JSON_CHAT,
        data=[{"message": "hello"}]
    )
    
    assert source.source_type == SourceType.JSON_CHAT
    
    # Invalid source type for chat
    with pytest.raises(ValueError, match="Invalid chat source type"):
        ChatSource(
            source_id="test",
            source_type=SourceType.CSV,  # CSV is not chat
            data=[{"message": "hello"}]
        )