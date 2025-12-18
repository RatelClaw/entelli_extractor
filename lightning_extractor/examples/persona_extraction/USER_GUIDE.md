# Persona Extraction User Guide

This guide provides step-by-step instructions for using the Lightning Data Extractor's persona extraction capabilities with the provided examples.

## 📋 Overview

The persona extraction feature analyzes multiple data sources to build comprehensive customer or patient personas. This demo includes examples for:

- **Banking Sector**: Customer demographics, transaction patterns, preferences, and behavioral insights
- **Healthcare Sector**: Patient profiles, health preferences, care utilization, and engagement patterns

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+** installed on your system
2. **Lightning Data Extractor** properly installed and configured
3. **OpenRouter API key** configured (see Configuration section)

### Step 1: Start the Lightning Data Extractor API

Navigate to the Lightning Data Extractor directory and start the FastAPI server:

```bash
cd lightning_extractor
python -m uvicorn src.lightning_extractor.api.app:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

You can verify it's running by visiting: `http://localhost:8000/docs` (Swagger UI)

**If Swagger UI shows a blank page:**
1. Try hard refresh: `Ctrl+F5` (Windows) or `Cmd+Shift+R` (Mac)
2. Clear browser cache and try again
3. Try a different browser (Chrome, Firefox, Safari)
4. Use the API directly with curl commands (see examples below)

### Step 2: Run the Persona Extraction Demo

Navigate to the persona extraction example directory:

```bash
cd lightning_extractor/examples/persona_extraction
```

Run all demos:
```bash
python persona_extraction_demo.py
```

Or run specific sector demos:
```bash
# Banking sector only
python persona_extraction_demo.py banking

# Healthcare sector only
python persona_extraction_demo.py healthcare
```

## 📊 Sample Data Overview

### Banking Sector Data

Located in `persona_data/`:

1. **banking_customers.csv**: Customer demographics, account information, and basic preferences
   - 10 sample customers with varied profiles
   - Fields: age, income, occupation, account type, credit score, etc.

2. **transaction_history.json**: Transaction patterns and spending behavior
   - Transaction details with categories and merchants
   - Spending pattern analysis and trends

3. **customer_preferences.pdf**: Behavioral preferences and communication patterns
   - Detailed behavioral profiles for key customers
   - Communication and product preferences

4. **survey_responses.txt**: Customer satisfaction and feature preferences
   - Survey responses about digital banking satisfaction
   - Feature usage patterns and improvement suggestions

### Healthcare Sector Data

1. **healthcare_patients.csv**: Patient demographics and health information
   - 10 sample patients with varied health profiles
   - Fields: age, insurance, conditions, visit patterns, preferences

2. **healthcare_preferences.json**: Patient preferences and wellness program data
   - Detailed preference profiles for lifestyle and care
   - Wellness program participation and engagement

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the `lightning_extractor/` directory:

```env
# OpenRouter Configuration (Required)
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Optional: Model Selection
OPENROUTER_DEFAULT_MODEL=anthropic/claude-3-haiku
OPENROUTER_EMBEDDING_MODEL=text-embedding-ada-002

# Optional: Performance Settings
MAX_PROCESSING_TIME=30
ENABLE_CACHING=true
PARALLEL_PROCESSING=true

# Optional: Vector Store (ChromaDB)
CHROMA_PERSIST_DIRECTORY=./chroma_db
CHROMA_COLLECTION_NAME=persona_extraction

# Optional: Redis Cache
REDIS_URL=redis://localhost:6379
CACHE_TTL=3600
```

### Getting OpenRouter API Key

1. Visit [OpenRouter.ai](https://openrouter.ai/)
2. Sign up for an account
3. Navigate to the API Keys section
4. Generate a new API key
5. Add it to your `.env` file

## 📡 API Usage

### Swagger UI Endpoints

If Swagger UI is working at `http://localhost:8000/docs`, you can test these endpoints directly:

1. **POST /api/v1/extract** - Create extraction request
2. **GET /api/v1/extract/{request_id}/status** - Check status  
3. **GET /api/v1/extract/{request_id}/stream** - Stream results
4. **GET /health** - Health check

### Direct API Calls

You can also make direct API calls to the extraction endpoint:

#### Banking Persona Extraction

```bash
curl -X POST "http://localhost:8000/api/v1/extract" \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_intent": "persona",
    "target_sector": "finance",
    "extraction_instructions": "Extract comprehensive customer personas focusing on demographics, financial behavior, digital engagement, and communication preferences.",
    "desired_output_schema": {
      "customer_id": "string",
      "demographic_profile": {
        "age_group": "string",
        "income_bracket": "string",
        "occupation_category": "string"
      },
      "financial_behavior": {
        "spending_personality": "string",
        "investment_risk_tolerance": "string"
      },
      "persona_segment": "string"
    },
    "data_sources": {
      "structured_sources": [
        {
          "source_id": "banking_customers",
          "source_type": "csv",
          "file_path": "./persona_data/banking_customers.csv"
        }
      ]
    }
  }'
```

#### Healthcare Persona Extraction

```bash
curl -X POST "http://localhost:8000/api/v1/extract" \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_intent": "persona",
    "target_sector": "healthcare",
    "extraction_instructions": "Extract comprehensive patient personas focusing on health profile, lifestyle preferences, and digital health adoption.",
    "desired_output_schema": {
      "patient_id": "string",
      "health_profile": {
        "age_group": "string",
        "chronic_conditions": "array",
        "care_utilization_level": "string"
      },
      "lifestyle_preferences": {
        "fitness_level": "string",
        "dietary_preferences": "array"
      },
      "patient_segment": "string"
    },
    "data_sources": {
      "structured_sources": [
        {
          "source_id": "healthcare_patients",
          "source_type": "csv",
          "file_path": "./persona_data/healthcare_patients.csv"
        }
      ]
    }
  }'
```

### Streaming Response Format

The API returns streaming JSON responses. Each line contains a result object:

```json
{
  "request_id": "req_123456789",
  "data": {
    "CUST001": {
      "demographic_profile": {
        "age_group": "30-40",
        "income_bracket": "Upper Middle",
        "occupation_category": "Technology"
      },
      "financial_behavior": {
        "spending_personality": "Tech-Savvy Spender",
        "investment_risk_tolerance": "Moderate"
      },
      "persona_segment": "Digital Native Professional"
    }
  },
  "confidence": {
    "CUST001": 0.85
  },
  "is_complete": false,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## 🎯 Customization Guide

### Adding Your Own Data

1. **Structured Data (CSV/JSON)**:
   - Place CSV files in the `persona_data/` directory
   - Update the `file_path` in your request
   - Ensure proper column headers and data types

2. **Unstructured Data (PDF/TXT)**:
   - Add PDF or text files to `persona_data/`
   - Include processing hints for better extraction

3. **Chat Data (JSON)**:
   - Format as JSON with conversation or interaction data
   - Include context about the data format

### Customizing Output Schema

Modify the `desired_output_schema` in your request to include fields specific to your use case:

```json
{
  "desired_output_schema": {
    "customer_id": "string",
    "custom_segment": "string",
    "behavioral_traits": {
      "risk_appetite": "string",
      "technology_adoption": "string",
      "communication_style": "string"
    },
    "predictive_insights": {
      "churn_risk": "string",
      "upsell_opportunities": "array",
      "next_best_action": "string"
    }
  }
}
```

### Sector-Specific Customization

#### Banking/Finance Sector
- Focus on financial behavior, risk tolerance, product preferences
- Include transaction patterns and investment interests
- Consider regulatory compliance requirements

#### Healthcare Sector
- Emphasize health conditions, care preferences, wellness goals
- Include technology comfort and digital health adoption
- Consider privacy and HIPAA compliance

#### Retail Sector
- Focus on shopping behavior, brand preferences, seasonal patterns
- Include channel preferences and loyalty indicators
- Consider purchase history and product affinity

### Advanced Extraction Instructions

Customize the `extraction_instructions` for specific insights:

```json
{
  "extraction_instructions": "
    Extract personas with focus on:
    1. Demographic segmentation for targeted marketing
    2. Behavioral patterns for personalization
    3. Communication preferences for engagement optimization
    4. Risk indicators for proactive intervention
    5. Cross-sell and upsell opportunities
    
    Derive actionable insights for:
    - Customer journey optimization
    - Product recommendation engines
    - Churn prevention strategies
    - Personalized communication campaigns
  "
}
```

## 🔍 Monitoring and Troubleshooting

### Health Check

Verify the API is running:
```bash
curl http://localhost:8000/health
```

### Logs and Debugging

1. **API Logs**: Check the console where you started the API server
2. **Request Validation**: Use the Swagger UI at `http://localhost:8000/docs`
3. **Data Issues**: Verify file paths and data formats in your requests

### Common Issues

1. **Connection Refused**: Ensure the API server is running on port 8000
2. **File Not Found**: Check file paths are relative to the API server's working directory
3. **OpenRouter Errors**: Verify your API key is valid and has sufficient credits
4. **Slow Processing**: Large files may take time; monitor the streaming responses

### Performance Optimization

1. **Caching**: Enable Redis caching for faster repeated extractions
2. **Parallel Processing**: Use multiple data sources for concurrent processing
3. **File Size**: For large files (>10MB), the system automatically uses RAG processing
4. **Model Selection**: Choose appropriate models based on speed vs. accuracy needs

## 📈 Expected Results

### Banking Sector Personas

Typical persona segments generated:
- **Digital Native Professional**: Tech-savvy, high income, mobile-first
- **Traditional High-Value**: Older, wealthy, prefers personal service
- **Young Professional**: Early career, growth-focused, price-sensitive
- **Family-Oriented Saver**: Conservative, stability-focused, long-term planning

### Healthcare Sector Personas

Typical patient segments generated:
- **Tech-Enabled Health Manager**: High digital adoption, proactive care
- **Traditional Care Seeker**: Prefers in-person visits, phone communication
- **Chronic Condition Manager**: High utilization, medication-focused
- **Wellness Enthusiast**: Prevention-focused, fitness-oriented

## 🔄 Next Steps

1. **Experiment with Different Data**: Add your own datasets to see how personas change
2. **Refine Output Schema**: Customize the schema for your specific business needs
3. **Integration**: Use the API in your applications for real-time persona generation
4. **Scaling**: Deploy the system in production for large-scale persona extraction

## 📞 Support

For issues or questions:
1. Check the API documentation at `http://localhost:8000/docs`
2. Review the logs for error messages
3. Ensure all dependencies are properly installed
4. Verify your OpenRouter API key and credits

## 🔐 Security Considerations

1. **API Keys**: Never commit API keys to version control
2. **Data Privacy**: Ensure compliance with data protection regulations
3. **Access Control**: Implement proper authentication for production use
4. **Data Handling**: Follow best practices for sensitive customer/patient data