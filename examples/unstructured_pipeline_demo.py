"""
Demo script for the Unstructured Data Processing Pipeline.

This demonstrates:
1. Document parsing (PDF, DOCX)
2. Document classification and ranking
3. Entity extraction using NER
4. Multi-method field extraction

Requirements: 5.1, 5.2, 5.3, 6.1, 6.2, 6.3, 6.4, 6.5
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from multi_agent_extractor.llm.factory import LLMProviderFactory
from multi_agent_extractor.agents.unstructured_analysis_agent import UnstructuredAnalysisAgent
from multi_agent_extractor.agents.entity_facts_extraction_agent import EntityFactsExtractionAgent
from multi_agent_extractor.tools.document_tools import (
    DocumentParserTool,
    DocumentClassifierTool,
    RelevanceRankerTool
)


async def demo_document_parsing():
    """Demo document parsing capabilities."""
    print("=" * 80)
    print("DEMO 1: Document Parsing")
    print("=" * 80)
    
    parser = DocumentParserTool()
    
    # Create a sample text file for testing
    test_file = "test_document.txt"
    with open(test_file, "w") as f:
        f.write("""
John Smith is the CEO of Acme Corporation.
The company is located in New York City.
Founded in 2010, Acme has grown to 500 employees.
Contact: john.smith@acme.com
Revenue in 2023: $50 million
        """.strip())
    
    try:
        # Parse the document
        doc = parser.parse(test_file)
        
        print(f"\nParsed Document:")
        print(f"  Path: {doc.path}")
        print(f"  Type: {doc.doc_type}")
        print(f"  Content length: {len(doc.content)} characters")
        print(f"  Metadata: {doc.metadata}")
        print(f"\nContent preview:")
        print(f"  {doc.content[:200]}...")
        
        # Classify the document
        classifier = DocumentClassifierTool()
        classification = classifier.classify(doc)
        
        print(f"\nDocument Classification:")
        print(f"  Structure type: {classification['structure_type']}")
        print(f"  Has tables: {classification['has_tables']}")
        print(f"  Has lists: {classification['has_lists']}")
        print(f"  Has sections: {classification['has_sections']}")
        print(f"  Has dates: {classification['has_dates']}")
        print(f"  Has emails: {classification['has_emails']}")
        
    finally:
        # Clean up
        if os.path.exists(test_file):
            os.remove(test_file)


async def demo_unstructured_analysis():
    """Demo the UnstructuredAnalysisAgent."""
    print("\n" + "=" * 80)
    print("DEMO 2: Unstructured Analysis Agent")
    print("=" * 80)
    
    # Create test documents
    test_files = []
    
    # Document 1: Company info
    doc1 = "company_info.txt"
    with open(doc1, "w") as f:
        f.write("""
Company Profile: TechStart Inc.

TechStart Inc. is a software company founded by Sarah Johnson in 2015.
The company specializes in AI-powered analytics tools.

Headquarters: San Francisco, California
Employees: 150
Annual Revenue: $25 million (2023)

Contact Information:
CEO: Sarah Johnson
Email: sarah@techstart.com
Phone: (555) 123-4567
        """.strip())
    test_files.append(doc1)
    
    # Document 2: Product info
    doc2 = "product_info.txt"
    with open(doc2, "w") as f:
        f.write("""
Product Catalog

DataViz Pro - Our flagship analytics platform
Price: $99/month
Features: Real-time dashboards, AI insights, custom reports

CloudSync - Data integration tool
Price: $49/month
Features: Multi-source sync, automated workflows
        """.strip())
    test_files.append(doc2)
    
    try:
        # Initialize LLM provider
        llm_provider = LLMProviderFactory.create_provider()
        
        # Initialize agent
        agent = UnstructuredAnalysisAgent(llm_provider)
        
        # Analyze documents
        intent = "Extract company information including founder, location, and revenue"
        output_schema = {
            "company_name": "string",
            "founder": "string",
            "location": "string",
            "revenue": "string",
            "employee_count": "number"
        }
        
        print(f"\nIntent: {intent}")
        print(f"\nOutput Schema: {output_schema}")
        
        analysis = await agent.analyze_documents(
            file_paths=test_files,
            intent=intent,
            output_schema=output_schema
        )
        
        print(f"\nDocument Analysis Results:")
        print(f"  Number of documents: {len(analysis.documents)}")
        print(f"\nRanked Documents:")
        for i, doc in enumerate(analysis.documents):
            print(f"  {i+1}. {doc.path}")
            print(f"     Relevance: {doc.relevance_score:.3f}")
            print(f"     Type: {doc.doc_type}")
        
        print(f"\nExtraction Strategy:")
        print(f"  Methods: {[m.value for m in analysis.strategy.methods]}")
        print(f"  Priority: {analysis.strategy.priority}")
        print(f"  Parameters: {analysis.strategy.parameters}")
        
    finally:
        # Clean up
        for f in test_files:
            if os.path.exists(f):
                os.remove(f)


async def demo_entity_extraction():
    """Demo the EntityFactsExtractionAgent."""
    print("\n" + "=" * 80)
    print("DEMO 3: Entity & Facts Extraction Agent")
    print("=" * 80)
    
    # Create test document
    test_file = "test_entities.txt"
    with open(test_file, "w") as f:
        f.write("""
Meeting Notes - Q4 2023 Planning

Date: December 15, 2023
Attendees: Alice Chen (VP Engineering), Bob Martinez (CTO), Carol White (Product Manager)

Key Decisions:
- Launch new product in Q1 2024
- Hire 10 engineers in San Francisco office
- Budget approved: $2 million
- Partnership with Microsoft announced

Action Items:
- Alice to finalize hiring plan by January 5, 2024
- Bob to review architecture by December 20, 2023
- Carol to prepare marketing materials
        """.strip())
    
    try:
        # Initialize LLM provider
        llm_provider = LLMProviderFactory.create_provider()
        
        # Parse document
        parser = DocumentParserTool()
        doc = parser.parse(test_file)
        
        # Initialize agent
        agent = EntityFactsExtractionAgent(
            llm_provider=llm_provider,
            spacy_model="en_core_web_sm"  # Use smaller model for demo
        )
        
        # Extract entities
        entities = agent._extract_entities([doc])
        
        print(f"\nExtracted Entities ({len(entities)} total):")
        
        # Group by entity type
        entities_by_type = {}
        for ent in entities:
            if ent.label not in entities_by_type:
                entities_by_type[ent.label] = []
            entities_by_type[ent.label].append(ent.text)
        
        for label, texts in sorted(entities_by_type.items()):
            print(f"\n  {label}:")
            for text in texts[:5]:  # Show first 5
                print(f"    - {text}")
        
        # Demo field extraction
        print(f"\n\nField Extraction Demo:")
        
        from multi_agent_extractor.models.agent_models import (
            ExtractionStrategy,
            ExtractionMethod
        )
        
        strategy = ExtractionStrategy(
            methods=[
                ExtractionMethod.DIRECT_ENTITY_MATCH,
                ExtractionMethod.SEMANTIC_SEARCH,
                ExtractionMethod.CHAIN_OF_THOUGHT
            ],
            priority=["0"],
            parameters={}
        )
        
        output_schema = {
            "meeting_date": "date",
            "attendees": "list",
            "budget": "string",
            "location": "string"
        }
        
        intent = "Extract meeting information including date, attendees, budget, and location"
        
        extracted_data = await agent.extract(
            documents=[doc],
            intent=intent,
            output_schema=output_schema,
            strategy=strategy
        )
        
        print(f"\nExtracted Data:")
        for field, value in extracted_data.items():
            print(f"  {field}: {value}")
        
    finally:
        # Clean up
        if os.path.exists(test_file):
            os.remove(test_file)


async def main():
    """Run all demos."""
    print("\n" + "=" * 80)
    print("UNSTRUCTURED DATA PROCESSING PIPELINE DEMO")
    print("=" * 80)
    
    try:
        # Demo 1: Document parsing
        await demo_document_parsing()
        
        # Demo 2: Unstructured analysis agent
        await demo_unstructured_analysis()
        
        # Demo 3: Entity extraction agent
        await demo_entity_extraction()
        
        print("\n" + "=" * 80)
        print("ALL DEMOS COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
