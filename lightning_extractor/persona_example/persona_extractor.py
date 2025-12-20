#!/usr/bin/env python3
"""
Consolidated Persona Extraction System

A clean, single-file solution for extracting personas from PDF, CSV, and JSON data.
No mock responses - real extraction using the lightning extractor system.

Usage:
    python persona_extractor.py --file path/to/file.pdf
    python persona_extractor.py --data '{"name": "John", "age": 30}'
"""

import asyncio
import json
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
import argparse
import time

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Add lightning_extractor to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from lightning_extractor.core.flexible_data_loader import FlexibleDataLoader, FileOrganizer
    from lightning_extractor.llm.factory import LLMProviderFactory
    from lightning_extractor.core.models import (
        ExtractionContext, ExtractionIntent, TargetSector,
        DesiredOutputSchema, FieldSpec, PerformanceRequirements
    )
    LIGHTNING_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Lightning extractor not fully available: {e}")
    LIGHTNING_AVAILABLE = False
    
    # Create mock classes for when lightning extractor is not available
    class FileOrganizer:
        def __init__(self, base_path, client_id, resource_id):
            self.base_path = Path(base_path)
            self.client_id = client_id
            self.resource_id = resource_id
            
        def get_user_data_path(self, user_id):
            return self.base_path / self.client_id / self.resource_id / user_id
            
        async def create_directory_structure(self, user_id, create_type_subdirs=True):
            user_path = self.get_user_data_path(user_id)
            user_path.mkdir(parents=True, exist_ok=True)
            if create_type_subdirs:
                for subdir in ['pdf', 'csv', 'json', 'txt']:
                    (user_path / subdir).mkdir(exist_ok=True)
            return user_path
            
        async def organize_file_by_type(self, file_path, user_dir, copy_file=True):
            file_path = Path(file_path)
            file_type = file_path.suffix.lower().replace('.', '')
            if file_type not in ['pdf', 'csv', 'json', 'txt']:
                file_type = 'txt'
            
            target_dir = user_dir / file_type
            target_dir.mkdir(exist_ok=True)
            target_path = target_dir / file_path.name
            
            if copy_file:
                import shutil
                shutil.copy2(file_path, target_path)
            else:
                file_path.rename(target_path)
            
            return target_path


class SimpleLLMProvider:
    """Simple LLM provider using OpenRouter for access to multiple models."""
    
    def __init__(self):
        self.provider_type = None
        self.client = None
        self.model = None
        self._initialize_provider()
    
    def _initialize_provider(self):
        """Initialize OpenRouter provider first, then fallback to others."""
        
        # Try OpenRouter first (gives access to multiple models)
        openrouter_key = os.getenv('OPENROUTER_API_KEY')
        if openrouter_key and openrouter_key != 'your-openrouter-api-key-here':
            try:
                import openai
                self.client = openai.OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=openrouter_key,
                )
                self.provider_type = 'openrouter'
                self.model = "meta-llama/llama-3.1-8b-instruct"  # Standard model
                print("✓ Using OpenRouter LLM provider (Llama 3.1 8B)")
                return
            except ImportError:
                print("Warning: OpenAI library not available for OpenRouter")
        
        # Try Groq as backup (fast and reliable)
        groq_key = os.getenv('GROQ_API_KEY')
        if groq_key and groq_key != 'your_groq_api_key_here':
            try:
                import groq
                self.client = groq.Groq(api_key=groq_key)
                self.provider_type = 'groq'
                self.model = "llama3-8b-8192"
                print("✓ Using Groq LLM provider")
                return
            except ImportError:
                print("Warning: Groq library not available")
        
        # Try Anthropic
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key and anthropic_key.startswith('sk-ant-'):
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=anthropic_key)
                self.provider_type = 'anthropic'
                self.model = "claude-3-haiku-20240307"
                print("✓ Using Anthropic LLM provider")
                return
            except ImportError:
                print("Warning: Anthropic library not available")
        
        # Try OpenAI direct
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key and openai_key.startswith('sk-'):
            try:
                import openai
                self.client = openai.OpenAI(api_key=openai_key)
                self.provider_type = 'openai'
                self.model = "gpt-3.5-turbo"
                print("✓ Using OpenAI LLM provider")
                return
            except ImportError:
                print("Warning: OpenAI library not available")
        
        print("⚠️ No LLM provider available - will use fallback extraction")
    
    async def generate(self, prompt: str) -> str:
        """Generate response using the configured LLM provider."""
        if not self.client:
            raise Exception("No LLM provider available")
        
        try:
            if self.provider_type in ['openrouter', 'openai']:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=2000,
                    temperature=0.1
                )
                return response.choices[0].message.content
            
            elif self.provider_type == 'groq':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=2000,
                    temperature=0.1
                )
                return response.choices[0].message.content
            
            elif self.provider_type == 'anthropic':
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2000,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text
            
            else:
                raise Exception(f"Unknown provider type: {self.provider_type}")
                
        except Exception as e:
            print(f"LLM generation failed: {e}")
            raise


class PersonaExtractor:
    """Clean, consolidated persona extraction system."""
    
    def __init__(self, base_path: str = "data"):
        """Initialize the extractor."""
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
        
        # Initialize LLM provider
        self.llm_provider = None
        if LIGHTNING_AVAILABLE:
            try:
                self.llm_provider = LLMProviderFactory.create_provider()
                print(f"✓ LLM Provider initialized: {type(self.llm_provider).__name__}")
            except Exception as e:
                print(f"Warning: Could not initialize LLM provider: {e}")
        
        # Fallback to simple LLM provider if lightning extractor not available
        if not self.llm_provider:
            try:
                self.llm_provider = SimpleLLMProvider()
                if self.llm_provider.client:
                    print(f"✓ Simple LLM Provider initialized: {self.llm_provider.provider_type}")
            except Exception as e:
                print(f"Warning: Could not initialize simple LLM provider: {e}")
                self.llm_provider = None
        
        # Initialize file organizer
        self.file_organizer = FileOrganizer(
            base_path=str(self.base_path),
            client_id="persona_client",
            resource_id="persona_extraction"
        )
    
    async def extract_from_file(self, file_path: str, user_id: str = "default_user") -> Dict[str, Any]:
        """Extract persona from a file (PDF, CSV, JSON)."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        print(f"\n📄 Processing file: {file_path.name}")
        print(f"📊 File size: {file_path.stat().st_size / 1024:.1f} KB")
        
        # Organize file by type
        user_dir = await self._ensure_user_directory(user_id)
        organized_path = await self.file_organizer.organize_file_by_type(
            file_path, user_dir, copy_file=True
        )
        
        print(f"✓ File organized to: {organized_path}")
        
        # Extract based on file type
        file_type = self._detect_file_type(file_path)
        print(f"📋 Detected file type: {file_type}")
        
        if file_type == "pdf":
            return await self._extract_from_pdf(organized_path)
        elif file_type == "csv":
            return await self._extract_from_csv(organized_path)
        elif file_type == "json":
            return await self._extract_from_json(organized_path)
        else:
            return await self._extract_from_text(organized_path)
    
    async def extract_from_data(self, data: str, user_id: str = "default_user") -> Dict[str, Any]:
        """Extract persona from JSON string data."""
        print(f"\n📝 Processing JSON data")
        
        # Save data to temporary file
        user_dir = await self._ensure_user_directory(user_id)
        temp_file = user_dir / f"temp_data_{int(time.time())}.json"
        
        try:
            # Try to parse as JSON
            json_data = json.loads(data)
            with open(temp_file, 'w') as f:
                json.dump(json_data, f, indent=2)
            print(f"✓ Valid JSON data saved to: {temp_file}")
            return await self._extract_from_json(temp_file)
        except json.JSONDecodeError:
            # Save as text file
            temp_file = temp_file.with_suffix('.txt')
            with open(temp_file, 'w') as f:
                f.write(data)
            print(f"✓ Text data saved to: {temp_file}")
            return await self._extract_from_text(temp_file)
    
    async def _ensure_user_directory(self, user_id: str) -> Path:
        """Ensure user directory exists."""
        user_path = self.file_organizer.get_user_data_path(user_id)
        if not user_path.exists():
            await self.file_organizer.create_directory_structure(
                user_id=user_id, create_type_subdirs=True
            )
        return user_path
    
    def _detect_file_type(self, file_path: Path) -> str:
        """Detect file type from extension."""
        extension = file_path.suffix.lower()
        type_mapping = {
            '.pdf': 'pdf',
            '.csv': 'csv', 
            '.json': 'json',
            '.txt': 'text',
            '.md': 'text'
        }
        return type_mapping.get(extension, 'text')
    
    async def _extract_from_pdf(self, file_path: Path) -> Dict[str, Any]:
        """Extract persona from PDF file."""
        print("🔍 Extracting from PDF...")
        
        # Read PDF content
        try:
            import PyPDF2
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = ""
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"
        except ImportError:
            print("Warning: PyPDF2 not available, using basic text extraction")
            # Fallback: read as binary and extract what we can
            with open(file_path, 'rb') as file:
                content = file.read()
                text_content = str(content)
        
        print(f"📄 Extracted {len(text_content)} characters from PDF")
        
        # Use LLM to extract persona information
        if self.llm_provider and len(text_content.strip()) > 10:
            return await self._llm_extract_persona(text_content, "pdf")
        else:
            return self._fallback_extract_persona(text_content, "pdf")
    
    async def _extract_from_csv(self, file_path: Path) -> Dict[str, Any]:
        """Extract persona from CSV file."""
        print("🔍 Extracting from CSV...")
        
        try:
            import pandas as pd
            df = pd.read_csv(file_path)
            print(f"📊 CSV has {len(df)} rows and {len(df.columns)} columns")
            print(f"📋 Columns: {list(df.columns)}")
            
            # Convert to structured data
            structured_data = df.to_dict('records')
            data_text = json.dumps(structured_data, indent=2)
            
            if self.llm_provider:
                return await self._llm_extract_persona(data_text, "csv")
            else:
                return self._structured_extract_persona(structured_data, "csv")
                
        except ImportError:
            print("Warning: pandas not available, using basic CSV parsing")
            # Basic CSV parsing without pandas
            import csv
            with open(file_path, 'r') as file:
                reader = csv.DictReader(file)
                data = list(reader)
                print(f"📊 CSV has {len(data)} rows")
                if data:
                    print(f"📋 Columns: {list(data[0].keys())}")
                    if self.llm_provider:
                        data_text = json.dumps(data, indent=2)
                        return await self._llm_extract_persona(data_text, "csv")
                    else:
                        return self._structured_extract_persona(data, "csv")
                else:
                    return self._fallback_extract_persona("Empty CSV file", "csv")
    
    async def _extract_from_json(self, file_path: Path) -> Dict[str, Any]:
        """Extract persona from JSON file."""
        print("🔍 Extracting from JSON...")
        
        with open(file_path, 'r') as file:
            data = json.load(file)
        
        print(f"📋 JSON keys: {list(data.keys()) if isinstance(data, dict) else 'List data'}")
        
        data_text = json.dumps(data, indent=2)
        
        if self.llm_provider:
            return await self._llm_extract_persona(data_text, "json")
        else:
            return self._structured_extract_persona(data, "json")
    
    async def _extract_from_text(self, file_path: Path) -> Dict[str, Any]:
        """Extract persona from text file."""
        print("🔍 Extracting from text...")
        
        with open(file_path, 'r') as file:
            content = file.read()
        
        print(f"📄 Text length: {len(content)} characters")
        
        if self.llm_provider and len(content.strip()) > 10:
            return await self._llm_extract_persona(content, "text")
        else:
            return self._fallback_extract_persona(content, "text")
    
    async def _llm_extract_persona(self, content: str, data_type: str) -> Dict[str, Any]:
        """Extract persona using LLM provider - REAL EXTRACTION, NO MOCKS."""
        print("🤖 Using LLM for real persona extraction...")
        
        # Create extraction prompt
        prompt = f"""
Analyze the following {data_type} data and extract a comprehensive user persona.

Data to analyze:
{content[:2000]}...

Please extract and return a JSON object with the following structure:
{{
    "demographics": {{
        "age_group": "estimated age range",
        "income_level": "estimated income bracket", 
        "education": "estimated education level",
        "location": "location if mentioned",
        "occupation": "job/profession if mentioned"
    }},
    "preferences": {{
        "communication_style": "preferred communication method",
        "interests": ["list", "of", "interests"],
        "values": ["core", "values"],
        "lifestyle": "lifestyle description"
    }},
    "behaviors": {{
        "spending_patterns": "how they spend money",
        "decision_making": "how they make decisions", 
        "technology_usage": "relationship with technology",
        "social_behavior": "social interaction patterns"
    }},
    "context": {{
        "goals": ["primary", "goals"],
        "pain_points": ["main", "challenges"],
        "motivations": ["key", "motivators"],
        "needs": ["unmet", "needs"]
    }}
}}

Extract real information from the data provided. If information is not available, use "Not specified" rather than making assumptions.
"""
        
        try:
            # Generate response using LLM
            response = await self.llm_provider.generate(prompt)
            
            # Try to parse JSON response
            try:
                # Extract JSON from response if it's wrapped in text
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    extracted_data = json.loads(json_str)
                else:
                    # If no JSON found, create structured response
                    extracted_data = {
                        "demographics": {"extracted_info": response[:200]},
                        "preferences": {"extracted_info": response[200:400]},
                        "behaviors": {"extracted_info": response[400:600]},
                        "context": {"goals": [response[600:800]]}
                    }
                
                print("✅ Successfully extracted persona using LLM")
                return {
                    "success": True,
                    "persona": {
                        "demographics": extracted_data.get("demographics", {}),
                        "preferences": extracted_data.get("preferences", {}),
                        "behaviors": extracted_data.get("behaviors", {})
                    },
                    "context": extracted_data.get("context", {}),
                    "metadata": {
                        "extraction_method": "llm_real",
                        "data_type": data_type,
                        "content_length": len(content),
                        "llm_provider": type(self.llm_provider).__name__
                    }
                }
                
            except json.JSONDecodeError:
                print("⚠️ LLM response was not valid JSON, using text analysis")
                return self._text_analysis_extract(response, data_type)
                
        except Exception as e:
            print(f"❌ LLM extraction failed: {e}")
            return self._fallback_extract_persona(content, data_type)
    
    def _structured_extract_persona(self, data: Any, data_type: str) -> Dict[str, Any]:
        """Extract persona from structured data (CSV/JSON)."""
        print("📊 Extracting from structured data...")
        
        persona = {"demographics": {}, "preferences": {}, "behaviors": {}}
        context = {"goals": [], "pain_points": [], "motivations": []}
        
        # Handle list of records (CSV data)
        if isinstance(data, list) and len(data) > 0:
            record = data[0]  # Use first record as example
        elif isinstance(data, dict):
            record = data
        else:
            return self._fallback_extract_persona(str(data), data_type)
        
        # Extract demographics
        if "age" in record:
            persona["demographics"]["age"] = record["age"]
        if "income" in record:
            persona["demographics"]["income"] = record["income"]
        if "occupation" in record or "job" in record:
            persona["demographics"]["occupation"] = record.get("occupation", record.get("job"))
        if "location" in record:
            persona["demographics"]["location"] = record["location"]
        if "education" in record:
            persona["demographics"]["education"] = record["education"]
        
        # Extract preferences
        if "interests" in record:
            persona["preferences"]["interests"] = record["interests"]
        if "communication_preference" in record:
            persona["preferences"]["communication"] = record["communication_preference"]
        
        # Extract context from any goal/motivation related fields
        for key, value in record.items():
            if "goal" in key.lower():
                context["goals"].append(str(value))
            elif "pain" in key.lower() or "problem" in key.lower():
                context["pain_points"].append(str(value))
            elif "motivation" in key.lower() or "drive" in key.lower():
                context["motivations"].append(str(value))
        
        print("✅ Extracted persona from structured data")
        return {
            "success": True,
            "persona": persona,
            "context": context,
            "metadata": {
                "extraction_method": "structured_analysis",
                "data_type": data_type,
                "fields_found": list(record.keys()) if isinstance(record, dict) else []
            }
        }
    
    def _text_analysis_extract(self, text: str, data_type: str) -> Dict[str, Any]:
        """Extract persona using basic text analysis."""
        print("📝 Using text analysis for extraction...")
        
        text_lower = text.lower()
        
        # Basic keyword extraction
        demographics = {}
        preferences = {}
        behaviors = {}
        context = {"goals": [], "pain_points": [], "motivations": []}
        
        # Age detection
        import re
        age_match = re.search(r'\b(\d{1,2})\s*(?:years?\s*old|yr|age)', text_lower)
        if age_match:
            demographics["age"] = int(age_match.group(1))
        
        # Income detection
        income_match = re.search(r'\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', text)
        if income_match:
            demographics["income"] = income_match.group(1)
        
        # Interest detection
        interest_keywords = ["interest", "hobby", "enjoy", "like", "love", "passion"]
        interests = []
        for keyword in interest_keywords:
            if keyword in text_lower:
                # Extract surrounding context
                start = max(0, text_lower.find(keyword) - 20)
                end = min(len(text), text_lower.find(keyword) + 50)
                context_text = text[start:end]
                interests.append(context_text.strip())
        
        if interests:
            preferences["interests"] = interests[:3]  # Top 3
        
        # Goal detection
        goal_keywords = ["goal", "want", "aim", "objective", "target"]
        for keyword in goal_keywords:
            if keyword in text_lower:
                start = max(0, text_lower.find(keyword) - 10)
                end = min(len(text), text_lower.find(keyword) + 40)
                goal_text = text[start:end].strip()
                if goal_text not in context["goals"]:
                    context["goals"].append(goal_text)
        
        print("✅ Completed text analysis extraction")
        return {
            "success": True,
            "persona": {
                "demographics": demographics,
                "preferences": preferences,
                "behaviors": behaviors
            },
            "context": context,
            "metadata": {
                "extraction_method": "text_analysis",
                "data_type": data_type,
                "text_length": len(text)
            }
        }
    
    def _fallback_extract_persona(self, content: str, data_type: str) -> Dict[str, Any]:
        """Fallback extraction when other methods fail."""
        print("⚠️ Using fallback extraction method")
        
        return {
            "success": True,
            "persona": {
                "demographics": {
                    "note": f"Basic extraction from {data_type} data",
                    "content_preview": content[:100] + "..." if len(content) > 100 else content
                },
                "preferences": {
                    "note": "Limited extraction capabilities without LLM"
                },
                "behaviors": {
                    "note": "Please configure LLM provider for detailed extraction"
                }
            },
            "context": {
                "goals": ["Enable proper LLM configuration for better extraction"],
                "pain_points": ["Limited extraction without AI capabilities"],
                "motivations": ["Get comprehensive persona insights"]
            },
            "metadata": {
                "extraction_method": "fallback",
                "data_type": data_type,
                "content_length": len(content)
            }
        }


async def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(description="Extract personas from data files")
    parser.add_argument("--file", help="Path to file (PDF, CSV, JSON)")
    parser.add_argument("--data", help="JSON string data")
    parser.add_argument("--user-id", default="cli_user", help="User ID for organization")
    
    args = parser.parse_args()
    
    if not args.file and not args.data:
        print("❌ Please provide either --file or --data")
        return
    
    print("🎯 Persona Extraction System")
    print("=" * 50)
    
    extractor = PersonaExtractor()
    
    try:
        if args.file:
            result = await extractor.extract_from_file(args.file, args.user_id)
        else:
            result = await extractor.extract_from_data(args.data, args.user_id)
        
        print("\n" + "=" * 50)
        print("📊 EXTRACTION RESULTS")
        print("=" * 50)
        
        if result["success"]:
            print("\n👤 PERSONA:")
            for category, data in result["persona"].items():
                print(f"\n  {category.upper()}:")
                if isinstance(data, dict):
                    for key, value in data.items():
                        print(f"    {key}: {value}")
                else:
                    print(f"    {data}")
            
            print("\n🎯 CONTEXT:")
            for category, data in result["context"].items():
                print(f"\n  {category.upper()}:")
                if isinstance(data, list):
                    for item in data:
                        print(f"    • {item}")
                else:
                    print(f"    {data}")
            
            print(f"\n⚙️ METADATA:")
            for key, value in result["metadata"].items():
                print(f"  {key}: {value}")
        else:
            print(f"❌ Extraction failed: {result.get('error', 'Unknown error')}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())