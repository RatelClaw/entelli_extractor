# Persona Extraction User Guide - User Data Isolation System

This guide provides step-by-step instructions for using the Lightning Data Extractor's **new User Data Isolation and Flexible Processing System** for persona extraction with the latest requirements.

## 📋 Overview

The persona extraction feature now supports **flexible data isolation** with two processing modes:

- **User-Isolated Processing**: Processes only data specific to a user_id (when provided)
- **General Processing**: Processes all available data for comprehensive analysis
- **Automatic Fallback**: Gracefully falls back to general processing when user data doesn't exist

### Key Features

✅ **Minimal Request Parameters**: Only `extraction_intent` and `desired_output` required  
✅ **Optional User Isolation**: Add `user_id` for user-specific processing  
✅ **Hierarchical Data Organization**: `raw_input/{client_id}/{resource_id}/{user_id}/`  
✅ **Multi-Format Support**: CSV, JSON, PDF, TXT files  
✅ **Sector Filtering**: Banking, healthcare, finance sector validation  
✅ **Quality Evaluation**: Built-in quality scoring and feedback loops  
✅ **Real-Time Streaming**: Intermediate results with progress tracking  

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+** installed on your system
2. **Lightning Data Extractor** properly installed
3. **Required Python packages**: pandas, pydantic

### **Option 1: Run as FastAPI Streaming API (Recommended for Production)**

**Start the FastAPI Server (ONLY ONCE - runs all endpoints):**
```bash
cd lightning_extractor
python -m uvicorn src.lightning_extractor.api.app:app --reload --host 0.0.0.0 --port 8000
```

**Access the API:**
- **Swagger UI**: `http://localhost:8000/docs`
- **Persona Endpoints**: `/api/v1/persona/*`
- **Health Check**: `http://localhost:8000/api/v1/persona/health`

**Upload Files and Extract Personas:**
1. Go to `http://localhost:8000/docs`
2. Use `/api/v1/persona/upload` to upload CSV/JSON/PDF files
3. Use `/api/v1/persona/extract` to create extraction requests
4. Use `/api/v1/persona/stream/{request_id}` to stream real-time results

**See detailed API instructions**: [API_QUICKSTART.md](../API_QUICKSTART.md)

### **Option 2: Run as Python Scripts (Good for Testing)**

**Navigate to Lightning Extractor Directory:**
```bash
cd lightning_extractor
```

**Run the Complete Demo:**
```bash
python examples/persona_extraction_demo.py
```

**Run Individual Component Demos:**
```bash
# Simple Request Handler Demo
python examples/simple_request_handler_demo.py

# Processing Mode Selector Demo  
python examples/processing_mode_selector_demo.py
```

### Step 3: Expected Output

The demo will show:
```
================================================================================
PERSONA EXTRACTION DEMO - User Data Isolation System
================================================================================

1. Components initialized:
   - SimpleRequestHandler: demo_client/demo_resource
   - FlexibleDataLoader: demo_client/demo_resource

2. Persona extraction schema defined:
   - Required fields: ['name', 'age', 'user_persona', 'user_context']
   - Optional fields: ['email', 'occupation', 'location', 'key_interests', 'financial_profile']
   - Derived fields: ['age_category', 'user_income_usd']

============================================================
DEMO 1: User-Isolated Persona Extraction
============================================================

✅ User-isolated processing: Loaded 2 files for user_12345
✅ General processing: Loaded 3 files for all users
✅ Error handling: Graceful fallback for non-existent users
✅ Data organization: Hierarchical structure working correctly
✅ Multi-format parsing: CSV, JSON, and TXT files processed
```

## 📊 Sample Data Structure

The demo includes pre-created sample data in the hierarchical structure:

```
lightning_extractor/
├── raw_input/
│   └── demo_client/
│       └── demo_resource/
│           ├── user_12345/                    # User-specific data
│           │   ├── banking_customer_data.csv
│           │   ├── banking_preferences.json
│           │   └── user_profile.txt
│           └── banking_customers_general.csv  # General data
```

### Sample Data Files

1. **banking_customer_data.csv**: User-specific customer demographics
   ```csv
   user_id,name,age,email,occupation,location,account_balance,account_type,credit_score,annual_income
   user_12345,John Smith,34,john.smith@email.com,Software Engineer,San Francisco,25000,Checking,750,95000
   ```

2. **banking_preferences.json**: User preferences and interests
   ```json
   {
     "user_id": "user_12345",
     "preferences": {
       "communication_channel": "email",
       "investment_risk_tolerance": "moderate",
       "mobile_banking": true
     },
     "interests": ["technology", "investing", "travel"],
     "financial_goals": ["retirement_planning", "home_purchase"]
   }
   ```

3. **user_profile.txt**: Detailed user profile information

## 🔧 API Usage with New System

### Simple Request Structure

The new system uses **minimal parameters** for easy integration:

```python
from lightning_extractor.core import (
    SimpleRequestHandler,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec
)

# Define what you want to extract
desired_output = DesiredOutputSchema(
    required_fields={
        "name": FieldSpec(description="Person's full name", data_type="string"),
        "age": FieldSpec(description="Person's age in years", data_type="integer"),
        "user_persona": FieldSpec(description="User persona classification", data_type="string")
    },
    optional_fields={
        "email": FieldSpec(description="Email address", data_type="string"),
        "occupation": FieldSpec(description="Job title", data_type="string")
    },
    derived_fields={
        "age_category": DerivedFieldSpec(
            description="Age category",
            calculation="'adult' if age >= 18 else 'minor'",
            source_fields=["age"],
            data_type="string"
        )
    }
)

# Create simple request
request = SimpleExtractionRequest(
    extraction_intent="persona",
    desired_output=desired_output,
    user_id="user_12345",  # Optional - for user-specific processing
    sector="banking"       # Optional - for sector filtering
)

# Process request
handler = SimpleRequestHandler()
async for result in handler.process_request(request):
    print(f"Status: {result.status}, Quality: {result.quality_score}")
    if result.is_final:
        print(f"Final result: {result.data}")
```

### Processing Modes

The system automatically selects the appropriate processing mode:

1. **User-Isolated Mode** (`user_id` provided + user data exists):
   ```python
   request = SimpleExtractionRequest(
       extraction_intent="persona",
       desired_output=schema,
       user_id="user_12345"  # Will process only this user's data
   )
   ```

2. **General Mode** (no `user_id` provided):
   ```python
   request = SimpleExtractionRequest(
       extraction_intent="persona", 
       desired_output=schema
       # Will process all available data
   )
   ```

3. **Fallback Mode** (`user_id` provided but no user data):
   ```python
   request = SimpleExtractionRequest(
       extraction_intent="persona",
       desired_output=schema,
       user_id="nonexistent_user"  # Will fallback to general processing with warning
   )
   ```

## 🎯 Adding Your Own Data

### Step 1: Create Directory Structure

```bash
# For user-specific data
mkdir -p raw_input/your_client/your_resource/your_user_id

# For general data  
mkdir -p raw_input/your_client/your_resource
```

### Step 2: Add Data Files

**Supported formats**: CSV, JSON, PDF, TXT, DOCX, Markdown

```bash
# User-specific files
cp your_user_data.csv raw_input/your_client/your_resource/your_user_id/
cp user_preferences.json raw_input/your_client/your_resource/your_user_id/

# General files
cp general_data.csv raw_input/your_client/your_resource/
```

### Step 3: Update Request

```python
handler = SimpleRequestHandler(
    base_data_path="raw_input",
    client_id="your_client", 
    resource_id="your_resource"
)

request = SimpleExtractionRequest(
    extraction_intent="persona",
    desired_output=your_schema,
    user_id="your_user_id"  # Optional
)
```

## 🔍 Data Validation and Monitoring

### Check Data Availability

```python
from lightning_extractor.core import FlexibleDataLoader

loader = FlexibleDataLoader(
    base_data_path="raw_input",
    client_id="your_client",
    resource_id="your_resource"
)

# Check what data is available
user_info = loader.get_data_path_info("user_12345")
print(f"User data path: {user_info['path']}")
print(f"Data exists: {user_info['exists']}")

general_info = loader.get_data_path_info()
print(f"General data path: {general_info['path']}")
print(f"Data exists: {general_info['exists']}")
```

### Validate Data Before Processing

```python
# Create processing context
context = handler.mode_selector.create_processing_context(request, mode)

# Validate data availability
validation = await loader.validate_data_availability(context)
print(f"Data available: {validation['data_available']}")
print(f"File count: {validation['file_count']}")
print(f"Issues: {validation['issues']}")
```

## 📈 Expected Results

### User-Isolated Processing
- **Data Sources**: Only files from `raw_input/{client_id}/{resource_id}/{user_id}/`
- **Processing Mode**: `user_isolated`
- **Use Case**: Personalized analysis, privacy-compliant processing

### General Processing  
- **Data Sources**: All files from `raw_input/{client_id}/{resource_id}/` (including subdirectories)
- **Processing Mode**: `general`
- **Use Case**: Comprehensive analysis, population-level insights

### Quality Evaluation
- **Quality Scores**: 0.0 to 1.0 based on required field extraction success
- **Intermediate Results**: Streamed during processing with progress indicators
- **Final Output**: Released only when quality thresholds are met

## 🔄 Advanced Features

### Derived Field Calculations

```python
derived_fields = {
    "bmi": DerivedFieldSpec(
        description="Body Mass Index",
        calculation="weight / (height ** 2)",
        source_fields=["weight", "height"],
        data_type="float"
    ),
    "full_name": DerivedFieldSpec(
        description="Full name",
        calculation="f'{first_name} {last_name}'",
        source_fields=["first_name", "last_name"], 
        data_type="string"
    )
}
```

### Sector Filtering

```python
request = SimpleExtractionRequest(
    extraction_intent="persona",
    desired_output=schema,
    sector="banking"  # Only processes banking-related files
)
```

### Enhanced Tracking

```python
request = SimpleExtractionRequest(
    extraction_intent="persona",
    desired_output=schema,
    user_id="user_12345",
    session_id="session_abc123",
    source_type="web_app",
    event_id="login_event_456",
    org_id="org_789"
)
```

## 🔧 Troubleshooting

### Common Issues

1. **No Data Found**:
   ```
   Issues: ['No data files found']
   ```
   **Solution**: Check file paths and ensure data files exist in the correct directory structure.

2. **User Data Not Found**:
   ```
   Warning: User data not found for user_id: xyz, using general data
   ```
   **Solution**: This is expected behavior - the system gracefully falls back to general processing.

3. **File Parsing Errors**:
   ```
   Error parsing file xyz.csv: ...
   ```
   **Solution**: Check file format and encoding. The system continues processing other files.

### Debug Mode

Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Data Path Verification

```python
# Check if directories exist
import os
user_path = "raw_input/demo_client/demo_resource/user_12345"
print(f"User directory exists: {os.path.exists(user_path)}")
print(f"Files in directory: {os.listdir(user_path) if os.path.exists(user_path) else 'Directory not found'}")
```

## � Neext Steps

1. **Run the Demo**: Start with `python examples/persona_extraction_demo.py`
2. **Add Your Data**: Create your own data files in the hierarchical structure
3. **Customize Schema**: Define your own `desired_output` schema
4. **Integrate**: Use the `SimpleRequestHandler` in your applications
5. **Scale**: Implement additional components like QualityEvaluator for production use

## 📞 Support

The new system is designed to be **simple and self-contained**. If you encounter issues:

1. **Check the Demo Output**: Run the demo to see expected behavior
2. **Verify Data Structure**: Ensure files are in the correct hierarchical directories
3. **Review Logs**: Enable debug logging to see detailed processing information
4. **Test Components**: Use individual component demos to isolate issues

## 🔐 Security and Privacy

The User Data Isolation system is designed with privacy in mind:

- **Data Isolation**: User-specific data is processed separately when `user_id` is provided
- **Hierarchical Organization**: Clear separation of user data in directory structure  
- **Graceful Fallback**: No user data leakage when falling back to general processing
- **Audit Trail**: Full tracking of processing modes and data sources used