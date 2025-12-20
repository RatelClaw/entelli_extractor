"""
Tests for core data models.
"""

import pytest
import tempfile
import os
from datetime import datetime
from pathlib import Path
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
    SimpleExtractionRequest,
    ProcessingContext,
    ProcessingResult,
    ProcessingMode,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    QualityRequirements,
)
from lightning_extractor.core.processing_mode_selector import ProcessingModeSelector
from lightning_extractor.core.exceptions import ProcessingModeError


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


def test_simple_extraction_request():
    """Test SimpleExtractionRequest with enhanced tracking identifiers."""
    desired_output = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="User's full name", data_type="string"),
            "user_persona": FieldSpec(description="User persona classification", data_type="string")
        },
        optional_fields={
            "occupation": FieldSpec(description="User's occupation", data_type="string")
        },
        derived_fields={
            "bmi": DerivedFieldSpec(
                description="Body Mass Index",
                calculation="weight / (height ** 2)",
                source_fields=["weight", "height"],
                data_type="float"
            )
        }
    )
    
    # Test with all tracking identifiers
    request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=desired_output,
        user_id="user_12345",
        sector="banking",
        session_id="session_abc123",
        source_type="web",
        event_id="event_xyz789",
        datetime_utc=datetime.utcnow(),
        org_id="org_456"
    )
    
    assert request.extraction_intent == "persona"
    assert request.user_id == "user_12345"
    assert request.sector == "banking"
    assert request.session_id == "session_abc123"
    assert request.source_type == "web"
    assert request.event_id == "event_xyz789"
    assert request.org_id == "org_456"
    assert request.datetime_utc is not None
    
    # Test with minimal required fields
    minimal_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=desired_output
    )
    
    assert minimal_request.extraction_intent == "persona"
    assert minimal_request.user_id is None
    assert minimal_request.sector is None


def test_simple_extraction_request_validation():
    """Test SimpleExtractionRequest validation rules."""
    desired_output = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="User's full name", data_type="string")
        }
    )
    
    # Test invalid extraction intent
    with pytest.raises(ValueError, match="Invalid extraction intent"):
        SimpleExtractionRequest(
            extraction_intent="invalid_intent",
            desired_output=desired_output
        )
    
    # Test invalid sector
    with pytest.raises(ValueError, match="Invalid sector"):
        SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            sector="invalid_sector"
        )


def test_processing_context():
    """Test ProcessingContext with enhanced tracking identifiers."""
    desired_output = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="User's full name", data_type="string")
        }
    )
    
    quality_requirements = QualityRequirements(
        required_fields=["name"],
        optional_fields=["occupation"],
        minimum_score=0.8,
        max_retry_attempts=3
    )
    
    context = ProcessingContext(
        request_id="req_12345",
        extraction_intent="persona",
        desired_output=desired_output,
        user_id="user_12345",
        sector="banking",
        processing_mode=ProcessingMode.USER_ISOLATED,
        quality_requirements=quality_requirements,
        session_id="session_abc123",
        source_type="web",
        event_id="event_xyz789",
        datetime_utc=datetime.utcnow(),
        org_id="org_456"
    )
    
    assert context.request_id == "req_12345"
    assert context.extraction_intent == "persona"
    assert context.user_id == "user_12345"
    assert context.sector == "banking"
    assert context.processing_mode == ProcessingMode.USER_ISOLATED
    assert context.session_id == "session_abc123"
    assert context.source_type == "web"
    assert context.event_id == "event_xyz789"
    assert context.org_id == "org_456"
    assert context.datetime_utc is not None
    assert context.created_at is not None


def test_processing_result():
    """Test ProcessingResult with enhanced tracking identifiers."""
    result = ProcessingResult(
        request_id="req_12345",
        status="complete",
        data={"name": "John Doe", "user_persona": "Tech Professional"},
        quality_score=0.95,
        is_final=True,
        processing_mode=ProcessingMode.USER_ISOLATED,
        user_id="user_12345",
        session_id="session_abc123",
        source_type="web",
        event_id="event_xyz789",
        datetime_utc=datetime.utcnow(),
        org_id="org_456",
        execution_time=8.5,
        sources_used=["user_data.csv"],
        missing_required_fields=[],
        populated_optional_fields=["occupation"],
        retry_attempt=1
    )
    
    assert result.request_id == "req_12345"
    assert result.status == "complete"
    assert result.quality_score == 0.95
    assert result.is_final is True
    assert result.processing_mode == ProcessingMode.USER_ISOLATED
    assert result.user_id == "user_12345"
    assert result.session_id == "session_abc123"
    assert result.source_type == "web"
    assert result.event_id == "event_xyz789"
    assert result.org_id == "org_456"
    assert result.datetime_utc is not None
    assert result.execution_time == 8.5
    assert result.retry_attempt == 1
    assert result.timestamp is not None


def test_desired_output_schema():
    """Test DesiredOutputSchema structure."""
    schema = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="User's full name", data_type="string"),
            "age": FieldSpec(description="User's age", data_type="integer")
        },
        optional_fields={
            "occupation": FieldSpec(description="User's occupation", data_type="string")
        },
        derived_fields={
            "bmi": DerivedFieldSpec(
                description="Body Mass Index",
                calculation="weight / (height ** 2)",
                source_fields=["weight", "height"],
                data_type="float"
            )
        }
    )
    
    assert len(schema.required_fields) == 2
    assert len(schema.optional_fields) == 1
    assert len(schema.derived_fields) == 1
    assert "name" in schema.required_fields
    assert "occupation" in schema.optional_fields
    assert "bmi" in schema.derived_fields


def test_quality_requirements():
    """Test QualityRequirements validation."""
    requirements = QualityRequirements(
        required_fields=["name", "age"],
        optional_fields=["occupation"],
        minimum_score=0.85,
        max_retry_attempts=5
    )
    
    assert requirements.required_fields == ["name", "age"]
    assert requirements.optional_fields == ["occupation"]
    assert requirements.minimum_score == 0.85
    assert requirements.max_retry_attempts == 5
    
    # Test defaults
    default_requirements = QualityRequirements(required_fields=["name"])
    assert default_requirements.minimum_score == 0.8
    assert default_requirements.max_retry_attempts == 3


def test_processing_mode_selector_initialization():
    """Test ProcessingModeSelector initialization."""
    selector = ProcessingModeSelector(
        base_data_path="test_data",
        client_id="test_client",
        resource_id="test_resource"
    )
    
    assert selector.base_data_path == Path("test_data")
    assert selector.client_id == "test_client"
    assert selector.resource_id == "test_resource"
    assert len(selector.mode_strategies) == 4


def test_processing_mode_selector_user_isolated_mode():
    """Test ProcessingModeSelector selects USER_ISOLATED mode when user data exists."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create user data directory with a test file
        user_data_path = Path(temp_dir) / "test_client" / "test_resource" / "user_123"
        user_data_path.mkdir(parents=True)
        (user_data_path / "test_data.csv").write_text("name,age\nJohn,30")
        
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123"
        )
        
        mode = selector.select_mode(request)
        assert mode == ProcessingMode.USER_ISOLATED


def test_processing_mode_selector_general_with_warning_mode():
    """Test ProcessingModeSelector selects GENERAL_WITH_WARNING when user_id provided but no data exists."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123"  # User ID provided but no data exists
        )
        
        mode = selector.select_mode(request)
        assert mode == ProcessingMode.GENERAL_WITH_WARNING


def test_processing_mode_selector_general_mode():
    """Test ProcessingModeSelector selects GENERAL mode for requests without user_id."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output
            # No user_id provided
        )
        
        mode = selector.select_mode(request)
        assert mode == ProcessingMode.GENERAL


def test_processing_mode_selector_knowledge_graph_mode():
    """Test ProcessingModeSelector selects GENERAL mode for knowledge_graph intent."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "entities": FieldSpec(description="Extracted entities", data_type="array")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="knowledge_graph",
            desired_output=desired_output,
            user_id="user_123"  # Even with user_id, should use GENERAL for knowledge graphs
        )
        
        mode = selector.select_mode(request)
        assert mode == ProcessingMode.GENERAL


def test_processing_mode_selector_user_data_exists():
    """Test _user_data_exists method."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create user data directory with a test file
        user_data_path = Path(temp_dir) / "test_client" / "test_resource" / "user_123"
        user_data_path.mkdir(parents=True)
        (user_data_path / "test_data.csv").write_text("name,age\nJohn,30")
        
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        # Should return True when data exists
        assert selector._user_data_exists("user_123", "persona") is True
        
        # Should return False when data doesn't exist
        assert selector._user_data_exists("user_456", "persona") is False


def test_processing_mode_selector_get_data_path_for_mode():
    """Test get_data_path_for_mode method."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        # Test USER_ISOLATED mode
        user_path = selector.get_data_path_for_mode(ProcessingMode.USER_ISOLATED, "user_123")
        expected_user_path = Path(temp_dir) / "test_client" / "test_resource" / "user_123"
        assert user_path == expected_user_path
        
        # Test GENERAL mode
        general_path = selector.get_data_path_for_mode(ProcessingMode.GENERAL)
        expected_general_path = Path(temp_dir) / "test_client" / "test_resource"
        assert general_path == expected_general_path
        
        # Test USER_ISOLATED mode without user_id should raise ValueError
        with pytest.raises(ValueError, match="user_id is required for USER_ISOLATED mode"):
            selector.get_data_path_for_mode(ProcessingMode.USER_ISOLATED)


def test_processing_mode_selector_validate_mode_requirements():
    """Test validate_mode_requirements method."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create user data directory with a test file
        user_data_path = Path(temp_dir) / "test_client" / "test_resource" / "user_123"
        user_data_path.mkdir(parents=True)
        (user_data_path / "test_data.csv").write_text("name,age\nJohn,30")
        
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            }
        )
        
        # Test valid USER_ISOLATED mode
        request_with_user = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123"
        )
        assert selector.validate_mode_requirements(ProcessingMode.USER_ISOLATED, request_with_user) is True
        
        # Test invalid USER_ISOLATED mode (no user_id)
        request_without_user = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output
        )
        assert selector.validate_mode_requirements(ProcessingMode.USER_ISOLATED, request_without_user) is False
        
        # Test valid GENERAL mode
        assert selector.validate_mode_requirements(ProcessingMode.GENERAL, request_without_user) is True


def test_processing_mode_selector_create_processing_context():
    """Test create_processing_context method."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            },
            optional_fields={
                "occupation": FieldSpec(description="User's occupation", data_type="string")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123",
            sector="banking",
            session_id="session_abc123"
        )
        
        context = selector.create_processing_context(request, ProcessingMode.USER_ISOLATED)
        
        assert context.extraction_intent == "persona"
        assert context.user_id == "user_123"
        assert context.sector == "banking"
        assert context.processing_mode == ProcessingMode.USER_ISOLATED
        assert context.session_id == "session_abc123"
        assert context.request_id is not None
        assert len(context.quality_requirements.required_fields) == 1
        assert len(context.quality_requirements.optional_fields) == 1
        assert context.quality_requirements.minimum_score == 0.8
        assert context.quality_requirements.max_retry_attempts == 3


def test_processing_mode_selector_get_mode_description():
    """Test get_mode_description method."""
    selector = ProcessingModeSelector()
    
    assert "user-specific data with complete isolation" in selector.get_mode_description(ProcessingMode.USER_ISOLATED)
    assert "all available data for comprehensive analysis" in selector.get_mode_description(ProcessingMode.GENERAL)
    assert "user-specific data not found" in selector.get_mode_description(ProcessingMode.GENERAL_WITH_WARNING)
    assert "combination of user-specific and general data" in selector.get_mode_description(ProcessingMode.HYBRID)


def test_processing_mode_selector_get_processing_strategy():
    """Test get_processing_strategy method."""
    with tempfile.TemporaryDirectory() as temp_dir:
        selector = ProcessingModeSelector(
            base_data_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string")
            }
        )
        
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123"
        )
        
        # Test USER_ISOLATED strategy
        strategy = selector.get_processing_strategy(ProcessingMode.USER_ISOLATED, request)
        assert strategy["isolation_enabled"] is True
        assert strategy["user_filtering"] is True
        assert "user_123" in strategy["cache_key_prefix"]
        
        # Test GENERAL strategy
        strategy = selector.get_processing_strategy(ProcessingMode.GENERAL, request)
        assert strategy["isolation_enabled"] is False
        assert strategy["user_filtering"] is False
        assert strategy["cache_key_prefix"] == "general"
        
        # Test GENERAL_WITH_WARNING strategy
        strategy = selector.get_processing_strategy(ProcessingMode.GENERAL_WITH_WARNING, request)
        assert strategy["isolation_enabled"] is False
        assert "warning" in strategy
        assert "user_123" in strategy["warning"]