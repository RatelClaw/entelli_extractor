#!/usr/bin/env python3
"""
Persona Extraction Demo

This demo showcases the Lightning Data Extractor's persona extraction capabilities
for different sectors (Banking and Healthcare). It demonstrates how to:

1. Configure extraction requests for persona building
2. Process multiple data sources (CSV, JSON, PDF, TXT)
3. Generate comprehensive persona profiles
4. Stream results in real-time

The demo includes sample data for:
- Banking sector: Customer demographics, transaction history, preferences
- Healthcare sector: Patient information, medical history, wellness preferences
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Dict, Any, List
import requests
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"
DEMO_DATA_PATH = Path(__file__).parent / "persona_data"

class PersonaExtractionDemo:
    """Demo class for persona extraction workflows"""
    
    def __init__(self, api_base_url: str = API_BASE_URL):
        self.api_base_url = api_base_url
        self.session = requests.Session()
        
    def create_banking_persona_request(self) -> Dict[str, Any]:
        """Create a persona extraction request for banking sector"""
        return {
            "extraction_intent": "persona",
            "target_sector": "finance",
            "extraction_instructions": """
            Extract comprehensive customer personas focusing on:
            1. Demographic profile (age, income, occupation, location)
            2. Financial behavior (spending patterns, investment preferences, risk tolerance)
            3. Digital engagement (channel preferences, technology adoption)
            4. Communication preferences (contact methods, frequency)
            5. Product interests and needs
            6. Lifestyle indicators from transaction patterns
            
            Derive insights about customer segments and personalization opportunities.
            """,
            "desired_output_schema": {
                "customer_id": "string",
                "demographic_profile": {
                    "age_group": "string",
                    "income_bracket": "string",
                    "occupation_category": "string",
                    "education_level": "string",
                    "life_stage": "string",
                    "geographic_region": "string"
                },
                "financial_behavior": {
                    "spending_personality": "string",
                    "investment_risk_tolerance": "string",
                    "financial_goals": "array",
                    "banking_relationship_depth": "string",
                    "product_usage_patterns": "object"
                },
                "digital_engagement": {
                    "digital_adoption_level": "string",
                    "preferred_channels": "array",
                    "mobile_app_engagement": "string",
                    "online_banking_frequency": "string"
                },
                "communication_preferences": {
                    "preferred_contact_method": "string",
                    "message_frequency_tolerance": "string",
                    "content_preferences": "array"
                },
                "persona_segment": "string",
                "personalization_opportunities": "array",
                "next_best_actions": "array"
            },
            "data_sources": {
                "structured_sources": [
                    {
                        "source_id": "banking_customers",
                        "source_type": "csv",
                        "file_path": str(DEMO_DATA_PATH / "banking_customers.csv"),
                        "schema_hint": {
                            "customer_id": "Primary key",
                            "demographics": "Age, gender, income, occupation, education",
                            "banking_info": "Account type, balance, credit score, tenure"
                        }
                    }
                ],
                "unstructured_sources": [
                    {
                        "source_id": "customer_preferences_doc",
                        "source_type": "pdf",
                        "file_path": str(DEMO_DATA_PATH / "customer_preferences.pdf"),
                        "processing_hint": "Extract behavioral preferences and communication patterns"
                    },
                    {
                        "source_id": "survey_responses",
                        "source_type": "txt",
                        "file_path": str(DEMO_DATA_PATH / "survey_responses.txt"),
                        "processing_hint": "Extract satisfaction levels and feature preferences"
                    }
                ],
                "chat_sources": [
                    {
                        "source_id": "transaction_data",
                        "source_type": "json_chat",
                        "data": self._convert_json_to_chat_format(DEMO_DATA_PATH / "transaction_history.json"),
                        "format_hint": "Transaction history and spending patterns"
                    }
                ]
            }
        }
    
    def create_healthcare_persona_request(self) -> Dict[str, Any]:
        """Create a persona extraction request for healthcare sector"""
        return {
            "extraction_intent": "persona",
            "target_sector": "healthcare",
            "extraction_instructions": """
            Extract comprehensive patient personas focusing on:
            1. Health profile (conditions, care utilization, medication adherence)
            2. Lifestyle and wellness preferences (diet, exercise, technology use)
            3. Communication and engagement patterns
            4. Care preferences (appointment timing, telehealth acceptance)
            5. Health goals and motivations
            6. Technology comfort and digital health adoption
            
            Identify patient segments for personalized care delivery and engagement strategies.
            """,
            "desired_output_schema": {
                "patient_id": "string",
                "health_profile": {
                    "age_group": "string",
                    "chronic_conditions": "array",
                    "care_utilization_level": "string",
                    "medication_adherence": "string",
                    "health_complexity": "string"
                },
                "lifestyle_preferences": {
                    "fitness_level": "string",
                    "dietary_preferences": "array",
                    "exercise_preferences": "array",
                    "wellness_engagement": "string"
                },
                "digital_health_adoption": {
                    "technology_comfort": "string",
                    "health_app_usage": "array",
                    "telehealth_acceptance": "boolean",
                    "digital_engagement_level": "string"
                },
                "care_preferences": {
                    "preferred_appointment_times": "string",
                    "communication_preference": "string",
                    "care_setting_preference": "string"
                },
                "patient_segment": "string",
                "engagement_opportunities": "array",
                "care_recommendations": "array"
            },
            "data_sources": {
                "structured_sources": [
                    {
                        "source_id": "healthcare_patients",
                        "source_type": "csv",
                        "file_path": str(DEMO_DATA_PATH / "healthcare_patients.csv"),
                        "schema_hint": {
                            "patient_id": "Primary key",
                            "demographics": "Age, gender, insurance type",
                            "health_info": "Conditions, visit patterns, preferences"
                        }
                    }
                ],
                "chat_sources": [
                    {
                        "source_id": "healthcare_preferences",
                        "source_type": "json_chat",
                        "data": self._convert_json_to_chat_format(DEMO_DATA_PATH / "healthcare_preferences.json"),
                        "format_hint": "Patient preferences and wellness program data"
                    }
                ]
            }
        }
    
    def _load_json_file(self, file_path: Path) -> Dict[str, Any]:
        """Load JSON data from file"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: File {file_path} not found. Using empty data.")
            return {}
    
    def _convert_json_to_chat_format(self, file_path: Path) -> List[Dict[str, Any]]:
        """Convert JSON file to chat format (list of dictionaries)"""
        json_data = self._load_json_file(file_path)
        if not json_data:
            return []
        
        # Convert the JSON object to a list of chat messages
        chat_messages = []
        
        # If it's a dictionary, convert each key-value pair to a message
        if isinstance(json_data, dict):
            for key, value in json_data.items():
                chat_messages.append({
                    "type": "data_entry",
                    "category": key,
                    "content": value,
                    "timestamp": datetime.now().isoformat()
                })
        elif isinstance(json_data, list):
            # If it's already a list, use it directly
            chat_messages = json_data
        else:
            # For other types, wrap in a single message
            chat_messages = [{
                "type": "data_entry",
                "content": json_data,
                "timestamp": datetime.now().isoformat()
            }]
        
        return chat_messages
    
    async def run_extraction(self, request_data: Dict[str, Any], demo_name: str):
        """Run persona extraction and display streaming results"""
        print(f"\n{'='*60}")
        print(f"RUNNING {demo_name.upper()} PERSONA EXTRACTION DEMO")
        print(f"{'='*60}")
        
        print(f"\n📋 Request Configuration:")
        print(f"   Intent: {request_data['extraction_intent']}")
        print(f"   Sector: {request_data['target_sector']}")
        print(f"   Data Sources: {len(request_data['data_sources']['structured_sources'])} structured, "
              f"{len(request_data['data_sources'].get('unstructured_sources', []))} unstructured, "
              f"{len(request_data['data_sources'].get('chat_sources', []))} chat")
        
        try:
            # Submit extraction request
            print(f"\n🚀 Submitting extraction request...")
            response = self.session.post(
                f"{self.api_base_url}/api/v1/extract",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code != 200:
                print(f"❌ Request failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return
            
            # Get request ID from response
            result = response.json()
            request_id = result.get('request_id')
            if not request_id:
                print(f"❌ No request ID received")
                return
            
            print(f"✅ Request accepted with ID: {request_id}")
            print(f"🌊 Starting streaming...")
            
            # Now stream the results
            stream_response = self.session.get(
                f"{self.api_base_url}/api/v1/extract/{request_id}/stream",
                stream=True
            )
            
            if stream_response.status_code != 200:
                print(f"❌ Streaming failed with status {stream_response.status_code}")
                print(f"Response: {stream_response.text}")
                return
            
            # Process streaming response (Server-Sent Events)
            result_count = 0
            for line in stream_response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    
                    # Parse SSE format
                    if line_str.startswith('data: '):
                        try:
                            data_str = line_str[6:]  # Remove 'data: ' prefix
                            result = json.loads(data_str)
                            result_count += 1
                            
                            print(f"\n📊 Result #{result_count} - {datetime.now().strftime('%H:%M:%S')}")
                            
                            # Show raw data for debugging
                            print(f"   🔍 Raw result data: {json.dumps(result, indent=2)}")
                            
                            if 'data' in result:
                                self._display_persona_result(result['data'], result_count)
                            
                            if result.get('status') == 'complete':
                                print(f"\n✅ Extraction completed successfully!")
                                print(f"   Total confidence: {result.get('confidence', {})}")
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"⚠️  Could not parse result: {e}")
                            continue
            
            print(f"\n📈 Demo completed with {result_count} streaming results")
            
        except requests.exceptions.ConnectionError:
            print(f"❌ Could not connect to API at {self.api_base_url}")
            print(f"   Make sure the Lightning Data Extractor API is running")
            print(f"   Start it with: cd lightning_extractor && python -m uvicorn src.lightning_extractor.api.app:app --reload")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
    
    def _display_persona_result(self, data: Dict[str, Any], result_num: int):
        """Display persona extraction results in a formatted way"""
        if not data:
            print("   No data in this result")
            return
        
        # Display first persona found
        for key, persona in data.items():
            if isinstance(persona, dict):
                print(f"   🎯 Persona: {key}")
                
                # Demographic Profile
                if 'demographic_profile' in persona:
                    demo = persona['demographic_profile']
                    print(f"      👤 Demographics: {demo.get('age_group', 'N/A')} | "
                          f"{demo.get('occupation_category', 'N/A')} | "
                          f"{demo.get('life_stage', 'N/A')}")
                
                # Behavior patterns (banking or healthcare specific)
                if 'financial_behavior' in persona:
                    behavior = persona['financial_behavior']
                    print(f"      💰 Financial: {behavior.get('spending_personality', 'N/A')} | "
                          f"Risk: {behavior.get('investment_risk_tolerance', 'N/A')}")
                
                if 'health_profile' in persona:
                    health = persona['health_profile']
                    print(f"      🏥 Health: {health.get('care_utilization_level', 'N/A')} | "
                          f"Conditions: {len(health.get('chronic_conditions', []))}")
                
                # Digital engagement
                if 'digital_engagement' in persona:
                    digital = persona['digital_engagement']
                    print(f"      📱 Digital: {digital.get('digital_adoption_level', 'N/A')} | "
                          f"Channels: {', '.join(digital.get('preferred_channels', [])[:2])}")
                
                if 'digital_health_adoption' in persona:
                    digital = persona['digital_health_adoption']
                    print(f"      📱 Digital Health: {digital.get('technology_comfort', 'N/A')} | "
                          f"Apps: {len(digital.get('health_app_usage', []))}")
                
                # Segment and opportunities
                segment = persona.get('persona_segment') or persona.get('patient_segment')
                if segment:
                    print(f"      🎯 Segment: {segment}")
                
                opportunities = persona.get('personalization_opportunities') or persona.get('engagement_opportunities', [])
                if opportunities:
                    print(f"      💡 Opportunities: {', '.join(opportunities[:2])}")
                
                break  # Only show first persona for brevity
    
    def run_banking_demo(self):
        """Run the banking sector persona extraction demo"""
        request = self.create_banking_persona_request()
        return asyncio.run(self.run_extraction(request, "Banking Sector"))
    
    def run_healthcare_demo(self):
        """Run the healthcare sector persona extraction demo"""
        request = self.create_healthcare_persona_request()
        return asyncio.run(self.run_extraction(request, "Healthcare Sector"))
    
    def run_all_demos(self):
        """Run all persona extraction demos"""
        print("🎭 LIGHTNING DATA EXTRACTOR - PERSONA EXTRACTION DEMOS")
        print("=" * 60)
        
        # Check if API is available
        try:
            health_check = self.session.get(f"{self.api_base_url}/health", timeout=5)
            if health_check.status_code != 200:
                print(f"❌ API health check failed. Please start the Lightning Data Extractor API.")
                return
        except:
            print(f"❌ Cannot connect to API at {self.api_base_url}")
            print(f"   Please start the API with:")
            print(f"   cd lightning_extractor && python -m uvicorn src.lightning_extractor.api.app:app --reload")
            return
        
        print(f"✅ API is running at {self.api_base_url}")
        
        # Run demos
        self.run_banking_demo()
        self.run_healthcare_demo()
        
        print(f"\n🎉 All persona extraction demos completed!")
        print(f"\nNext steps:")
        print(f"1. Explore the generated personas for insights")
        print(f"2. Customize the output schema for your specific needs")
        print(f"3. Add your own data sources to the persona_data/ folder")
        print(f"4. Modify extraction instructions for different persona aspects")


def main():
    """Main demo function"""
    demo = PersonaExtractionDemo()
    
    # Check command line arguments for specific demo
    import sys
    if len(sys.argv) > 1:
        if sys.argv[1] == "banking":
            demo.run_banking_demo()
        elif sys.argv[1] == "healthcare":
            demo.run_healthcare_demo()
        else:
            print("Usage: python persona_extraction_demo.py [banking|healthcare]")
    else:
        demo.run_all_demos()


if __name__ == "__main__":
    main()