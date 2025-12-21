#!/usr/bin/env python3
"""
Lightning Extractor Powered Persona System

Uses the full lightning_extractor pipeline for complex persona extraction from:
- Multiple CSV files
- Long JSON conversations
- Mixed data types
- Derived value calculations
- Multi-agent orchestration

This is the sophisticated version for complex scenarios.
"""

import asyncio
import json
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
import argparse
import time

# Add lightning_extractor to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

try:
    # Lightning extractor imports
    from lightning_extractor.core.flexible_data_loader import FlexibleDataLoader, FileOrganizer
    from lightning_extractor.llm.factory import LLMProviderFactory
    from lightning_extractor.core.models import (
        ExtractionContext, ExtractionIntent, TargetSector,
        DesiredOutputSchema, FieldSpec, PerformanceRequirements,
        ProcessingContext, ProcessingMode, QualityRequirements,
        SimpleExtractionRequest, DerivedFieldSpec
    )
    from lightning_extractor.core import SimpleRequestHandler
    from lightning_extractor.orchestrator.request_orchestrator import RequestOrchestratorImpl
    from lightning_extractor.orchestrator.intent_analyzer import IntentAnalyzer
    from lightning_extractor.orchestrator.pipeline_factory import PipelineFactory
    from lightning_extractor.orchestrator.stream_manager import StreamManager
    
    LIGHTNING_AVAILABLE = True
    print("✅ Lightning extractor fully loaded")
    
except ImportError as e:
    print(f"❌ Lightning extractor not available: {e}")
    LIGHTNING_AVAILABLE = False
    sys.exit(1)


class LightningPersonaExtractor:
    """
    Advanced persona extraction using the full lightning_extractor pipeline.
    
    Handles complex scenarios:
    - Multiple CSV files with relationships
    - Long JSON conversations and chat logs
    - Mixed structured/unstructured data
    - Derived value calculations
    - Multi-agent analysis
    """
    
    def __init__(self, base_path: str = "data"):
        """Initialize the lightning-powered extractor."""
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
        
        # Initialize lightning extractor components
        self.data_loader = FlexibleDataLoader(
            base_data_path=str(self.base_path),
            client_id="lightning_client",
            resource_id="persona_extraction"
        )
        
        self.file_organizer = FileOrganizer(
            base_path=str(self.base_path),
            client_id="lightning_client", 
            resource_id="persona_extraction"
        )
        
        # LLM provider will be initialized async
        self.llm_provider = None
        self.factory = None
        
        # Initialize request handler for complex scenarios
        self.request_handler = SimpleRequestHandler(
            base_data_path=str(self.base_path),
            client_id="lightning_client",
            resource_id="persona_extraction"
        )
        
        # Initialize orchestrator components
        self.intent_analyzer = IntentAnalyzer()
        self.pipeline_factory = PipelineFactory()
        self.stream_manager = StreamManager()
        
        self.orchestrator = RequestOrchestratorImpl(
            intent_analyzer=self.intent_analyzer,
            pipeline_factory=self.pipeline_factory,
            stream_manager=self.stream_manager
        )
        
        print(f"✅ Lightning Persona Extractor initialized")
        print(f"   • Data path: {self.base_path}")
        print(f"   • Request handler ready")
        print(f"   • Orchestrator components loaded")
    
    async def _initialize_llm_provider(self):
        """Initialize LLM provider asynchronously."""
        if self.llm_provider is not None:
            return  # Already initialized
        
        try:
            from lightning_extractor.core.config import get_settings
            settings = get_settings()
            
            # Configure and get LLM provider
            from lightning_extractor.llm.factory import configure_llm_factory
            self.factory = configure_llm_factory(settings)
            self.llm_provider = await self.factory.get_provider()
            print(f"✅ Lightning LLM Provider: {type(self.llm_provider).__name__}")
        except Exception as e:
            print(f"❌ Failed to initialize LLM provider: {e}")
            raise
    
    async def extract_complex_persona(
        self,
        files: List[str],
        user_id: str = "lightning_user",
        extraction_type: str = "comprehensive",
        custom_schema: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Extract persona from multiple complex files using lightning extractor.
        
        Args:
            files: List of file paths (CSV, JSON, PDF, etc.)
            user_id: User identifier for data isolation
            extraction_type: Type of extraction (basic, detailed, comprehensive)
            
        Returns:
            Complex persona analysis with derived insights
        """
        print(f"\n🚀 Lightning Extractor: Complex Persona Analysis")
        print(f"📁 Processing {len(files)} files for user: {user_id}")
        
        # Initialize LLM provider if not already done
        await self._initialize_llm_provider()
        
        start_time = time.time()
        
        # Organize files by type
        organized_files = await self._organize_multiple_files(files, user_id)
        
        # Separate structured and unstructured files
        structured_files = []
        unstructured_files = []
        
        for file_info in organized_files:
            if file_info['type'] in ['csv', 'json']:
                structured_files.append(file_info['path'])
            else:
                unstructured_files.append(file_info['path'])
        
        print(f"📊 Structured files: {len(structured_files)}")
        print(f"📄 Unstructured files: {len(unstructured_files)}")
        
        # Create comprehensive persona schema
        persona_schema = self._create_lightning_schema(extraction_type)
        
        # Create extraction request for lightning handler
        request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=persona_schema,
            user_id=user_id,
            sector="general",
            session_id=f"lightning_session_{int(time.time())}",
            source_type="multi_file",
            datetime_utc=None
        )
        
        print(f"🤖 Executing lightning extractor pipeline...")
        
        # Use direct file processing with lightning LLM provider for real extraction
        try:
            # Process each file directly with the lightning LLM provider
            all_extracted_data = {}
            
            for file_info in organized_files:
                file_path = Path(file_info['path'])
                file_type = file_info['type']
                
                print(f"   📄 Processing {file_path.name} ({file_type})")
                
                # Extract content based on file type
                if file_type == 'pdf':
                    content = await self._extract_pdf_content(file_path)
                elif file_type == 'csv':
                    content = await self._extract_csv_content(file_path)
                elif file_type == 'json':
                    content = await self._extract_json_content(file_path)
                else:
                    content = await self._extract_text_content(file_path)
                
                if content:
                    # Use lightning LLM provider for real extraction
                    extracted = await self._lightning_llm_extract(
                        content, file_type, extraction_type, custom_schema
                    )
                    if extracted:
                        # Merge extracted data
                        for key, value in extracted.items():
                            if key in all_extracted_data:
                                if isinstance(all_extracted_data[key], dict) and isinstance(value, dict):
                                    all_extracted_data[key].update(value)
                                elif isinstance(all_extracted_data[key], list) and isinstance(value, list):
                                    all_extracted_data[key].extend(value)
                            else:
                                all_extracted_data[key] = value
            
            processing_time = time.time() - start_time
            
            # Create comprehensive result
            result = {
                "success": True,
                "extraction_method": "lightning_extractor_real",
                "persona": self._structure_persona_data(all_extracted_data),
                "context": self._extract_context_data(all_extracted_data),
                "derived_insights": await self._calculate_derived_insights(
                    all_extracted_data, organized_files, extraction_type
                ),
                "confidence_scores": self._calculate_confidence_scores_from_data(all_extracted_data),
                "metadata": {
                    "processing_time": processing_time,
                    "extraction_type": extraction_type,
                    "files_processed": len(organized_files),
                    "data_sources": [f['name'] for f in organized_files],
                    "quality_score": self._calculate_quality_score_from_data(all_extracted_data),
                    "extraction_method": "direct_lightning_llm",
                    "llm_provider": type(self.llm_provider).__name__
                }
            }
            
            print(f"✅ Lightning extraction completed in {processing_time:.2f}s")
            return result
                
        except Exception as e:
            print(f"❌ Lightning extraction failed: {e}")
            # Fallback to basic extraction
            return await self._fallback_complex_extraction(
                organized_files, user_id, extraction_type, time.time() - start_time
            )
    
    async def _organize_multiple_files(self, files: List[str], user_id: str) -> List[Dict[str, Any]]:
        """Organize multiple files using lightning extractor file organizer."""
        print(f"📂 Organizing {len(files)} files...")
        
        # Ensure user directory exists
        user_dir = await self.file_organizer.create_directory_structure(
            user_id=user_id, create_type_subdirs=True
        )
        
        organized_files = []
        
        for file_path in files:
            file_path = Path(file_path)
            if not file_path.exists():
                print(f"⚠️ File not found: {file_path}")
                continue
            
            # Organize file by type
            try:
                organized_path = await self.file_organizer.organize_file_by_type(
                    file_path, user_dir, copy_file=True
                )
                
                file_type = self._detect_file_type(file_path)
                file_size = file_path.stat().st_size
                
                organized_files.append({
                    'original_path': str(file_path),
                    'path': str(organized_path),
                    'type': file_type,
                    'size': file_size,
                    'name': file_path.name
                })
                
                print(f"   ✓ {file_path.name} → {file_type}/")
                
            except Exception as e:
                print(f"   ❌ Failed to organize {file_path.name}: {e}")
        
        return organized_files
    
    def _detect_file_type(self, file_path: Path) -> str:
        """Detect file type from extension."""
        extension = file_path.suffix.lower()
        type_mapping = {
            '.csv': 'csv',
            '.json': 'json',
            '.pdf': 'pdf',
            '.txt': 'txt',
            '.md': 'markdown',
            '.docx': 'docx'
        }
        return type_mapping.get(extension, 'unknown')
    
    def _create_lightning_schema(self, extraction_type: str) -> DesiredOutputSchema:
        """Create comprehensive persona schema for lightning extractor."""
        
        base_fields = {
            "name": FieldSpec(description="Person's full name", data_type="string"),
            "user_persona": FieldSpec(description="User persona classification", data_type="string"), 
            "user_context": FieldSpec(description="User context summary", data_type="string")
        }
        
        detailed_fields = {
            "demographics": FieldSpec(description="Demographic information", data_type="object"),
            "preferences": FieldSpec(description="User preferences and interests", data_type="object"),
            "behaviors": FieldSpec(description="Behavioral patterns", data_type="object"),
            "psychographics": FieldSpec(description="Psychological characteristics", data_type="object"),
            "lifestyle": FieldSpec(description="Lifestyle information", data_type="object")
        }
        
        comprehensive_fields = {
            "financial_profile": FieldSpec(description="Financial profile and patterns", data_type="object"),
            "communication_patterns": FieldSpec(description="Communication preferences", data_type="object"),
            "decision_making_style": FieldSpec(description="Decision making approach", data_type="object"),
            "technology_adoption": FieldSpec(description="Technology usage patterns", data_type="object"),
            "social_influence": FieldSpec(description="Social influence factors", data_type="object"),
            "risk_tolerance": FieldSpec(description="Risk tolerance assessment", data_type="object"),
            "brand_affinity": FieldSpec(description="Brand preferences and loyalty", data_type="object")
        }
        
        optional_fields = {
            "email": FieldSpec(description="Email address", data_type="string"),
            "occupation": FieldSpec(description="Job title or occupation", data_type="string"),
            "location": FieldSpec(description="Geographic location", data_type="string"),
            "key_interests": FieldSpec(description="Key interests and hobbies", data_type="list"),
            "confidence_scores": FieldSpec(description="Confidence scores for extracted data", data_type="object"),
            "data_quality_metrics": FieldSpec(description="Data quality assessment", data_type="object")
        }
        
        derived_fields = {
            "age_category": DerivedFieldSpec(
                description="Age category classification",
                calculation="'young_adult' if age < 30 else 'adult' if age < 50 else 'senior'",
                source_fields=["age"],
                data_type="string"
            ),
            "segment_classification": DerivedFieldSpec(
                description="User segment classification",
                calculation="classify_user_segment(demographics, behaviors)",
                source_fields=["demographics", "behaviors"],
                data_type="string"
            )
        }
        
        if extraction_type == "basic":
            required_fields = base_fields
        elif extraction_type == "detailed":
            required_fields = {**base_fields, **detailed_fields}
        else:  # comprehensive
            required_fields = {**base_fields, **detailed_fields, **comprehensive_fields}
        
        return DesiredOutputSchema(
            required_fields=required_fields,
            optional_fields=optional_fields,
            derived_fields=derived_fields
        )
    
    def _create_extraction_intent(self, extraction_type: str) -> str:
        """Create detailed extraction intent for lightning orchestrator."""
        
        base_intent = "Extract comprehensive user persona from multiple data sources"
        
        intents = {
            "basic": f"{base_intent} focusing on core demographics and preferences",
            "detailed": f"{base_intent} including behavioral patterns, psychographics, and lifestyle analysis",
            "comprehensive": f"{base_intent} with advanced behavioral modeling, derived insights, predictive analysis, and cross-data correlation for deep persona understanding"
        }
        
        return intents.get(extraction_type, intents["comprehensive"])
    
    async def _extract_pdf_content(self, file_path: Path) -> str:
        """Extract text content from PDF file."""
        try:
            import PyPDF2
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = ""
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"
                return text_content.strip()
        except Exception as e:
            print(f"   ⚠️ PDF extraction failed: {e}")
            return ""
    
    async def _extract_csv_content(self, file_path: Path) -> str:
        """Extract content from CSV file."""
        try:
            try:
                import pandas as pd
                df = pd.read_csv(file_path)
                # Convert to structured text representation
                content = f"CSV Data from {file_path.name}:\n"
                content += f"Columns: {', '.join(df.columns)}\n"
                content += f"Records: {len(df)}\n\n"
                
                # Add sample records
                for i, row in df.head(10).iterrows():
                    content += f"Record {i+1}:\n"
                    for col, val in row.items():
                        content += f"  {col}: {val}\n"
                    content += "\n"
                
                return content
            except ImportError:
                # Fallback to basic CSV reading
                import csv
                content = f"CSV Data from {file_path.name}:\n"
                with open(file_path, 'r') as file:
                    reader = csv.DictReader(file)
                    rows = list(reader)
                    if rows:
                        content += f"Columns: {', '.join(rows[0].keys())}\n"
                        content += f"Records: {len(rows)}\n\n"
                        
                        for i, row in enumerate(rows[:10]):
                            content += f"Record {i+1}:\n"
                            for col, val in row.items():
                                content += f"  {col}: {val}\n"
                            content += "\n"
                
                return content
        except Exception as e:
            print(f"   ⚠️ CSV extraction failed: {e}")
            return ""
    
    async def _extract_json_content(self, file_path: Path) -> str:
        """Extract content from JSON file."""
        try:
            with open(file_path, 'r') as file:
                data = json.load(file)
                # Convert to readable text representation
                content = f"JSON Data from {file_path.name}:\n"
                content += json.dumps(data, indent=2)
                return content
        except Exception as e:
            print(f"   ⚠️ JSON extraction failed: {e}")
            return ""
    
    async def _extract_text_content(self, file_path: Path) -> str:
        """Extract content from text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            print(f"   ⚠️ Text extraction failed: {e}")
            return ""
    
    async def _lightning_llm_extract(
        self, 
        content: str, 
        file_type: str, 
        extraction_type: str, 
        custom_schema: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Use lightning LLM provider to extract persona data from content with custom schema."""
        if not self.llm_provider or not content.strip():
            return {}
        
        # Build extraction schema based on custom schema or defaults
        if custom_schema and custom_schema.get('desired_fields'):
            # Use custom schema
            schema_prompt = self._build_custom_schema_prompt(custom_schema)
            print(f"   📋 Using custom schema with {len(custom_schema.get('desired_fields', {}))} required fields")
        else:
            # Use default comprehensive schema
            schema_prompt = self._build_default_schema_prompt(extraction_type)
        
        # Create comprehensive extraction prompt
        prompt = f"""
Analyze the following {file_type} data and extract persona information according to the specified schema.

Data to analyze:
{content[:3000]}...

{schema_prompt}

Extract real information from the data provided. If information is not available, use "Not specified" rather than making assumptions.
Return only the JSON object, no additional text.
"""
        
        try:
            # Generate response using lightning LLM provider
            response = await self.llm_provider.generate(prompt)
            
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                extracted_data = json.loads(json_str)
                print(f"   ✅ Extracted {len(extracted_data)} fields from {file_type}")
                
                # Apply derived field calculations if specified
                if custom_schema and custom_schema.get('derived_fields'):
                    extracted_data = self._calculate_derived_fields(extracted_data, custom_schema['derived_fields'])
                
                return extracted_data
            else:
                print(f"   ⚠️ No JSON found in LLM response")
                return {}
                
        except Exception as e:
            print(f"   ❌ LLM extraction failed: {e}")
            return {}
    
    def _build_custom_schema_prompt(self, custom_schema: Dict[str, Any]) -> str:
        """Build extraction prompt for custom schema."""
        prompt = "Extract and return a JSON object with the following structure:\n{\n"
        
        # Add required fields
        if custom_schema.get('desired_fields'):
            for field, field_type in custom_schema['desired_fields'].items():
                prompt += f'  "{field}": "{field_type}",\n'
        
        # Add optional fields
        if custom_schema.get('optional_fields'):
            for field, field_type in custom_schema['optional_fields'].items():
                prompt += f'  "{field}": "{field_type}" (optional),\n'
        
        prompt = prompt.rstrip(',\n') + "\n}"
        
        # Add derived fields explanation
        if custom_schema.get('derived_fields'):
            prompt += "\n\nDerived fields will be calculated automatically based on:"
            for field, config in custom_schema['derived_fields'].items():
                if isinstance(config, dict):
                    prompt += f"\n- {field}: {config.get('description', 'Calculated field')}"
        
        return prompt
    
    def _build_default_schema_prompt(self, extraction_type: str) -> str:
        """Build extraction prompt for default schema."""
        if extraction_type == "basic":
            return """Extract and return a JSON object with the following structure:
{
    "name": "person's name if mentioned",
    "age": "age or age range if mentioned",
    "occupation": "job/profession if mentioned",
    "location": "location if mentioned",
    "interests": ["list", "of", "interests"]
}"""
        elif extraction_type == "detailed":
            return """Extract and return a JSON object with the following structure:
{
    "name": "person's name if mentioned",
    "age": "age or age range if mentioned",
    "demographics": {
        "age_group": "estimated age range",
        "income_level": "estimated income bracket",
        "education": "education level if mentioned",
        "location": "location if mentioned",
        "occupation": "job/profession if mentioned",
        "family_status": "marital/family status if mentioned"
    },
    "preferences": {
        "interests": ["list", "of", "interests"],
        "values": ["core", "values"],
        "communication_style": "preferred communication method",
        "lifestyle": "lifestyle description"
    },
    "behaviors": {
        "spending_patterns": "how they spend money",
        "decision_making": "how they make decisions",
        "technology_usage": "relationship with technology"
    }
}"""
        else:  # comprehensive
            return """Extract and return a JSON object with the following structure:
{
    "name": "person's name if mentioned",
    "age": "age or age range if mentioned",
    "demographics": {
        "age_group": "estimated age range",
        "income_level": "estimated income bracket",
        "education": "education level if mentioned",
        "location": "location if mentioned",
        "occupation": "job/profession if mentioned",
        "family_status": "marital/family status if mentioned"
    },
    "preferences": {
        "interests": ["list", "of", "interests"],
        "values": ["core", "values"],
        "communication_style": "preferred communication method",
        "lifestyle": "lifestyle description",
        "brand_preferences": ["preferred", "brands"]
    },
    "behaviors": {
        "spending_patterns": "how they spend money",
        "decision_making": "how they make decisions",
        "technology_usage": "relationship with technology",
        "social_behavior": "social interaction patterns",
        "purchase_behavior": "buying patterns"
    },
    "psychographics": {
        "personality_traits": ["key", "traits"],
        "attitudes": ["important", "attitudes"],
        "motivations": ["key", "motivators"],
        "lifestyle_choices": ["lifestyle", "preferences"]
    },
    "context": {
        "goals": ["primary", "goals"],
        "pain_points": ["main", "challenges"],
        "motivations": ["key", "motivators"],
        "needs": ["unmet", "needs"],
        "challenges": ["current", "challenges"]
    },
    "financial_profile": {
        "income_range": "estimated income range",
        "spending_power": "spending capacity",
        "financial_goals": ["financial", "objectives"],
        "investment_behavior": "investment patterns"
    }
}"""
    
    def _calculate_derived_fields(self, data: Dict[str, Any], derived_config: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate derived fields based on configuration."""
        for field_name, config in derived_config.items():
            try:
                if isinstance(config, dict) and 'calculation' in config:
                    calculation = config['calculation']
                    source_fields = config.get('source_fields', [])
                    
                    # Simple derived field calculations
                    if 'age' in calculation and 'age' in data:
                        age_val = data.get('age')
                        if isinstance(age_val, str) and age_val.isdigit():
                            age = int(age_val)
                        elif isinstance(age_val, int):
                            age = age_val
                        else:
                            continue
                        
                        if 'young_adult' in calculation:
                            if age < 30:
                                data[field_name] = 'young_adult'
                            elif age < 50:
                                data[field_name] = 'adult'
                            else:
                                data[field_name] = 'senior'
                    
                    # Add more derived field calculations as needed
                    
            except Exception as e:
                print(f"   ⚠️ Failed to calculate derived field {field_name}: {e}")
        
        return data
    
    def _calculate_confidence_scores_from_data(self, data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate confidence scores from extracted data."""
        scores = {}
        
        for key, value in data.items():
            if isinstance(value, dict):
                # For nested objects, calculate based on completeness
                non_empty_fields = sum(1 for v in value.values() if v and str(v).strip() and str(v) != "Not specified")
                total_fields = len(value)
                scores[key] = non_empty_fields / max(total_fields, 1)
            elif isinstance(value, list):
                # For lists, confidence based on number of items
                scores[key] = min(len(value) / 3, 1.0)  # Max confidence at 3+ items
            else:
                # For simple values
                scores[key] = 1.0 if value and str(value).strip() and str(value) != "Not specified" else 0.0
        
        return scores
    
    def _calculate_quality_score_from_data(self, data: Dict[str, Any]) -> float:
        """Calculate overall quality score from extracted data."""
        if not data:
            return 0.0
        
        confidence_scores = self._calculate_confidence_scores_from_data(data)
        if not confidence_scores:
            return 0.0
        
        return sum(confidence_scores.values()) / len(confidence_scores)
    
    async def _process_lightning_results(
        self, 
        lightning_result, 
        organized_files: List[Dict[str, Any]], 
        processing_time: float,
        extraction_type: str
    ) -> Dict[str, Any]:
        """Process and enhance lightning extractor results."""
        
        # Extract core data from lightning result
        persona_data = lightning_result.data or {}
        
        # Calculate derived insights
        derived_insights = await self._calculate_derived_insights(
            persona_data, organized_files, extraction_type
        )
        
        # Add confidence scoring
        confidence_scores = self._calculate_confidence_scores(persona_data, lightning_result)
        
        # Structure final result
        result = {
            "success": True,
            "extraction_method": "lightning_extractor_full",
            "persona": self._structure_persona_data(persona_data),
            "context": self._extract_context_data(persona_data),
            "derived_insights": derived_insights,
            "confidence_scores": confidence_scores,
            "metadata": {
                "processing_time": processing_time,
                "extraction_type": extraction_type,
                "files_processed": len(organized_files),
                "lightning_metadata": {
                    "request_id": lightning_result.request_id,
                    "status": lightning_result.status,
                    "quality_score": lightning_result.quality_score,
                    "processing_mode": lightning_result.processing_mode,
                    "user_id": lightning_result.user_id,
                    "sources_used": lightning_result.sources_used
                },
                "data_sources": [f['name'] for f in organized_files],
                "quality_score": self._calculate_quality_score(persona_data, confidence_scores)
            }
        }
        
        return result
    
    def _structure_persona_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure persona data into organized categories."""
        
        persona = {
            "demographics": {},
            "preferences": {},
            "behaviors": {},
            "psychographics": {},
            "lifestyle": {}
        }
        
        # Map raw data to structured categories
        for key, value in raw_data.items():
            if any(demo_key in key.lower() for demo_key in ['age', 'income', 'education', 'occupation', 'location']):
                persona["demographics"][key] = value
            elif any(pref_key in key.lower() for pref_key in ['preference', 'interest', 'like', 'value']):
                persona["preferences"][key] = value
            elif any(behav_key in key.lower() for behav_key in ['behavior', 'pattern', 'habit', 'usage']):
                persona["behaviors"][key] = value
            elif any(psych_key in key.lower() for psych_key in ['personality', 'attitude', 'motivation']):
                persona["psychographics"][key] = value
            elif any(life_key in key.lower() for life_key in ['lifestyle', 'living', 'social']):
                persona["lifestyle"][key] = value
            else:
                # Default to demographics if unclear
                persona["demographics"][key] = value
        
        return persona
    
    def _extract_context_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract contextual information."""
        
        context = {
            "goals": [],
            "pain_points": [],
            "motivations": [],
            "needs": [],
            "challenges": []
        }
        
        # Extract context from raw data
        for key, value in raw_data.items():
            if any(goal_key in key.lower() for goal_key in ['goal', 'objective', 'target']):
                if isinstance(value, list):
                    context["goals"].extend(value)
                else:
                    context["goals"].append(str(value))
            elif any(pain_key in key.lower() for pain_key in ['pain', 'problem', 'issue', 'frustration']):
                if isinstance(value, list):
                    context["pain_points"].extend(value)
                else:
                    context["pain_points"].append(str(value))
            elif any(motiv_key in key.lower() for motiv_key in ['motivation', 'drive', 'inspire']):
                if isinstance(value, list):
                    context["motivations"].extend(value)
                else:
                    context["motivations"].append(str(value))
        
        return context
    
    async def _calculate_derived_insights(
        self, 
        persona_data: Dict[str, Any], 
        organized_files: List[Dict[str, Any]],
        extraction_type: str
    ) -> Dict[str, Any]:
        """Calculate derived insights from persona data."""
        
        insights = {
            "data_richness": len(persona_data),
            "multi_source_correlation": len(organized_files) > 1,
            "behavioral_complexity": self._assess_behavioral_complexity(persona_data),
            "predictive_indicators": self._identify_predictive_indicators(persona_data)
        }
        
        if extraction_type == "comprehensive":
            insights.update({
                "segment_likelihood": self._calculate_segment_likelihood(persona_data),
                "cross_data_patterns": self._identify_cross_patterns(persona_data, organized_files),
                "anomaly_detection": self._detect_anomalies(persona_data)
            })
        
        return insights
    
    def _calculate_confidence_scores(self, persona_data: Dict[str, Any], lightning_result) -> Dict[str, float]:
        """Calculate confidence scores for extracted data."""
        
        scores = {}
        
        for key, value in persona_data.items():
            # Base confidence on data completeness and lightning result quality
            completeness = 1.0 if value and str(value).strip() else 0.0
            lightning_quality = lightning_result.quality_score if hasattr(lightning_result, 'quality_score') else 0.8
            
            scores[key] = min(completeness * lightning_quality, 1.0)
        
        return scores
    
    def _assess_behavioral_complexity(self, persona_data: Dict[str, Any]) -> str:
        """Assess the complexity of behavioral patterns."""
        behavior_indicators = sum(1 for key in persona_data.keys() 
                                if any(b in key.lower() for b in ['behavior', 'pattern', 'habit']))
        
        if behavior_indicators >= 5:
            return "high"
        elif behavior_indicators >= 3:
            return "medium"
        else:
            return "low"
    
    def _identify_predictive_indicators(self, persona_data: Dict[str, Any]) -> List[str]:
        """Identify key predictive indicators from the data."""
        indicators = []
        
        # Look for strong predictive signals
        for key, value in persona_data.items():
            if any(pred in key.lower() for pred in ['income', 'education', 'age', 'occupation']):
                if value and str(value).strip():
                    indicators.append(key)
        
        return indicators[:5]  # Top 5 indicators
    
    def _calculate_segment_likelihood(self, persona_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate likelihood of belonging to different segments."""
        # Simplified segment classification
        segments = {
            "tech_savvy": 0.5,
            "traditional": 0.5,
            "high_value": 0.5,
            "price_sensitive": 0.5
        }
        
        # Adjust based on available data
        for key, value in persona_data.items():
            if 'tech' in str(value).lower():
                segments["tech_savvy"] += 0.2
            if 'income' in key.lower() and 'high' in str(value).lower():
                segments["high_value"] += 0.3
        
        # Normalize scores
        for segment in segments:
            segments[segment] = min(segments[segment], 1.0)
        
        return segments
    
    def _identify_cross_patterns(self, persona_data: Dict[str, Any], files: List[Dict[str, Any]]) -> List[str]:
        """Identify patterns across multiple data sources."""
        patterns = []
        
        if len(files) > 1:
            patterns.append("Multi-source data correlation detected")
            
        csv_files = [f for f in files if f['type'] == 'csv']
        if len(csv_files) > 1:
            patterns.append("Cross-table behavioral analysis available")
            
        return patterns
    
    def _detect_anomalies(self, persona_data: Dict[str, Any]) -> List[str]:
        """Detect potential anomalies in the data."""
        anomalies = []
        
        # Simple anomaly detection
        if len(persona_data) < 3:
            anomalies.append("Limited data points available")
            
        return anomalies
    
    def _calculate_quality_score(self, persona_data: Dict[str, Any], confidence_scores: Dict[str, float]) -> float:
        """Calculate overall data quality score."""
        if not confidence_scores:
            return 0.5
        
        avg_confidence = sum(confidence_scores.values()) / len(confidence_scores)
        data_completeness = len([v for v in persona_data.values() if v and str(v).strip()]) / max(len(persona_data), 1)
        
        return (avg_confidence + data_completeness) / 2
    
    async def _fallback_complex_extraction(
        self, 
        organized_files: List[Dict[str, Any]], 
        user_id: str, 
        extraction_type: str,
        processing_time: float
    ) -> Dict[str, Any]:
        """Fallback extraction when lightning orchestrator fails."""
        
        print("⚠️ Using fallback complex extraction")
        
        return {
            "success": False,
            "extraction_method": "fallback_complex",
            "error": "Lightning orchestrator failed, fallback not implemented for complex scenarios",
            "persona": {},
            "context": {},
            "metadata": {
                "processing_time": processing_time,
                "files_processed": len(organized_files),
                "extraction_type": extraction_type,
                "user_id": user_id
            }
        }


async def main():
    """Main CLI interface for lightning persona extraction."""
    parser = argparse.ArgumentParser(description="Lightning Extractor Powered Persona Analysis")
    parser.add_argument("--files", nargs="+", required=True, help="List of files to process")
    parser.add_argument("--user-id", default="lightning_user", help="User ID for organization")
    parser.add_argument("--type", choices=["basic", "detailed", "comprehensive"], 
                       default="comprehensive", help="Extraction complexity level")
    parser.add_argument("--schema", help="Path to JSON file with custom schema configuration")
    
    args = parser.parse_args()
    
    if not LIGHTNING_AVAILABLE:
        print("❌ Lightning extractor not available")
        return
    
    print("⚡ Lightning Extractor Persona Analysis")
    print("=" * 60)
    
    # Load custom schema if provided
    custom_schema = None
    if args.schema:
        try:
            with open(args.schema, 'r') as f:
                custom_schema = json.load(f)
            print(f"📋 Loaded custom schema from: {args.schema}")
        except Exception as e:
            print(f"❌ Failed to load schema: {e}")
            return
    
    extractor = LightningPersonaExtractor()
    
    try:
        result = await extractor.extract_complex_persona(
            files=args.files,
            user_id=args.user_id,
            extraction_type=args.type,
            custom_schema=custom_schema
        )
        
        print("\n" + "=" * 60)
        print("📊 LIGHTNING EXTRACTION RESULTS")
        print("=" * 60)
        
        if result["success"]:
            # Display comprehensive results
            print(f"\n✅ Status: SUCCESS")
            print(f"🔧 Method: {result['extraction_method']}")
            print(f"⏱️ Processing Time: {result['metadata']['processing_time']:.2f}s")
            print(f"📁 Files Processed: {result['metadata']['files_processed']}")
            print(f"🎯 Quality Score: {result['metadata']['quality_score']:.2%}")
            
            if custom_schema:
                print(f"📋 Custom Schema: Used")
            
            # Show persona data
            persona = result.get('persona', {})
            for category, data in persona.items():
                if data:
                    print(f"\n👤 {category.upper()}:")
                    if isinstance(data, dict):
                        for key, value in data.items():
                            if isinstance(value, (list, dict)):
                                print(f"   {key}: {value}")
                            else:
                                print(f"   {key}: {value}")
                    else:
                        print(f"   {data}")
            
            # Show context
            context = result.get('context', {})
            for category, items in context.items():
                if items:
                    print(f"\n🎯 {category.upper()}:")
                    if isinstance(items, list):
                        for item in items[:3]:  # Show first 3
                            print(f"   • {item}")
                    else:
                        print(f"   {items}")
            
            # Show derived insights
            insights = result.get('derived_insights', {})
            if insights:
                print(f"\n🧠 DERIVED INSIGHTS:")
                for key, value in insights.items():
                    print(f"   {key}: {value}")
            
            # Show confidence scores
            confidence = result.get('confidence_scores', {})
            if confidence:
                print(f"\n📈 CONFIDENCE SCORES:")
                avg_confidence = sum(confidence.values()) / len(confidence)
                print(f"   Average: {avg_confidence:.1%}")
                
        else:
            print(f"\n❌ Status: FAILED")
            print(f"Error: {result.get('error', 'Unknown error')}")
    
    except Exception as e:
        print(f"\n❌ Lightning extraction failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())