# 🚀 Persona Extraction API - Quick Start Guide

## Overview

This guide shows you how to run the **Persona Extraction API** with the new User Data Isolation system as a **FastAPI streaming service**.

## ✅ What You Get

- **File Upload Endpoint**: Upload CSV, JSON, PDF, TXT files
- **Persona Extraction Endpoint**: Extract personas with user isolation
- **Streaming Results**: Real-time Server-Sent Events (SSE)
- **Data Management**: Check available data and file information
- **One Server**: All endpoints in a single FastAPI server

## 🎯 Quick Start (3 Steps)

### Step 1: Start the FastAPI Server

```bash
# Navigate to lightning_extractor directory
cd lightning_extractor

# Start the server (ONLY ONCE - runs all endpoints)
python -m uvicorn src.lightning_extractor.api.app:app --reload --host 0.0.0.0 --port 8000
```

**That's it!** The server is now running with ALL endpoints including persona extraction.

### Step 2: Verify Server is Running

Open your browser and go to:
```
http://localhost:8000/docs
```

You should see the **Swagger UI** with all API endpoints including:
- `/api/v1/persona/upload` - Upload files
- `/api/v1/persona/extract` - Create extraction request
- `/api/v1/persona/stream/{request_id}` - Stream results
- `/api/v1/persona/data/info` - Check available data
- `/api/v1/persona/health` - Health check

### Step 3: Test the API

**Option A: Use Swagger UI (Easiest)**
1. Go to `http://localhost:8000/docs`
2. Click on `/api/v1/persona/health` → "Try it out" → "Execute"
3. You should see: `{"success": true, "message": "Persona extraction service is healthy"}`

**Option B: Use curl**
```bash
curl http://localhost:8000/api/v1/persona/health
```

## 📤 How to Upload Files and Extract Personas

### Method 1: Using Swagger UI (Recommended for Testing)

1. **Go to Swagger UI**: `http://localhost:8000/docs`

2. **Upload Files**:
   - Find `/api/v1/persona/upload` endpoint
   - Click "Try it out"
   - Click "Add file" and select your CSV/JSON/PDF files
   - (Optional) Enter `user_id` for user-specific data
   - (Optional) Enter `sector` (banking, healthcare, etc.)
   - Click "Execute"

3. **Create Extraction Request**:
   - Find `/api/v1/persona/extract` endpoint
   - Click "Try it out"
   - Modify the JSON request body:
     ```json
     {
       "extraction_intent": "persona",
       "user_id": "user_12345",
       "sector": "banking",
       "required_fields": ["name", "age", "user_persona", "user_context"],
       "optional_fields": ["email", "occupation", "location"]
     }
     ```
   - Click "Execute"
   - **Copy the `request_id`** from the response

4. **Stream Results**:
   - Find `/api/v1/persona/stream/{request_id}` endpoint
   - Click "Try it out"
   - Paste your `request_id`
   - Click "Execute"
   - Watch real-time streaming results!

### Method 2: Using curl Commands

**1. Upload Files (User-Specific)**
```bash
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@banking_customer_data.csv" \
  -F "files=@banking_preferences.json" \
  -F "user_id=user_12345" \
  -F "sector=banking"
```

**2. Upload Files (General)**
```bash
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@general_customers.csv" \
  -F "sector=banking"
```

**3. Create Extraction Request**
```bash
curl -X POST "http://localhost:8000/api/v1/persona/extract" \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_intent": "persona",
    "user_id": "user_12345",
    "sector": "banking",
    "required_fields": ["name", "age", "user_persona", "user_context"],
    "optional_fields": ["email", "occupation", "location"]
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Persona extraction request created",
  "request_id": "abc-123-def",
  "processing_mode": "user_isolated",
  "data_available": true,
  "file_count": 2,
  "stream_url": "/api/v1/persona/stream/abc-123-def"
}
```

**4. Stream Results (Server-Sent Events)**
```bash
curl -N "http://localhost:8000/api/v1/persona/stream/abc-123-def"
```

You'll see real-time streaming output like:
```
data: {"request_id": "abc-123-def", "status": "processing", "quality_score": 0.0, ...}

data: {"request_id": "abc-123-def", "status": "intermediate", "quality_score": 0.45, ...}

data: {"request_id": "abc-123-def", "status": "complete", "quality_score": 0.90, ...}

event: complete
data: {"message": "Extraction completed"}
```

### Method 3: Using Python Requests

```python
import requests
import json

# Base URL
BASE_URL = "http://localhost:8000/api/v1/persona"

# 1. Upload files
files = [
    ('files', open('banking_customer_data.csv', 'rb')),
    ('files', open('banking_preferences.json', 'rb'))
]
data = {
    'user_id': 'user_12345',
    'sector': 'banking'
}
response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
print("Upload:", response.json())

# 2. Create extraction request
request_data = {
    "extraction_intent": "persona",
    "user_id": "user_12345",
    "sector": "banking",
    "required_fields": ["name", "age", "user_persona", "user_context"],
    "optional_fields": ["email", "occupation", "location"]
}
response = requests.post(f"{BASE_URL}/extract", json=request_data)
result = response.json()
print("Extract:", result)

request_id = result['request_id']

# 3. Stream results
response = requests.get(f"{BASE_URL}/stream/{request_id}", stream=True)
for line in response.iter_lines():
    if line:
        print(line.decode('utf-8'))
```

## 📊 Check Available Data

**Check User-Specific Data:**
```bash
curl "http://localhost:8000/api/v1/persona/data/info?user_id=user_12345"
```

**Check General Data:**
```bash
curl "http://localhost:8000/api/v1/persona/data/info"
```

**Response:**
```json
{
  "success": true,
  "path_info": {
    "mode": "user_isolated",
    "user_id": "user_12345",
    "path": "raw_input/api_client/persona_extraction/user_12345",
    "exists": true
  },
  "files": [
    {
      "name": "banking_customer_data.csv",
      "type": "csv",
      "size": 201,
      "sector_hint": "banking"
    },
    {
      "name": "banking_preferences.json",
      "type": "json",
      "size": 374,
      "sector_hint": "banking"
    }
  ],
  "file_count": 2
}
```

## 🎯 Processing Modes

The API automatically selects the processing mode:

### User-Isolated Mode
```json
{
  "user_id": "user_12345",  // Provided
  "sector": "banking"
}
```
- **Processes**: Only files in `raw_input/api_client/persona_extraction/user_12345/`
- **Use Case**: Privacy-compliant, personalized analysis

### General Mode
```json
{
  "user_id": null,  // Not provided
  "sector": "banking"
}
```
- **Processes**: All files in `raw_input/api_client/persona_extraction/` (including subdirectories)
- **Use Case**: Comprehensive analysis, population-level insights

### Fallback Mode
```json
{
  "user_id": "nonexistent_user",  // Provided but no data exists
  "sector": "banking"
}
```
- **Processes**: Falls back to general data with warning
- **Use Case**: Graceful degradation

## 🔧 Advanced Usage

### Custom Schema

```json
{
  "extraction_intent": "persona",
  "user_id": "user_12345",
  "sector": "banking",
  "custom_required_fields": {
    "customer_id": {
      "description": "Unique customer identifier",
      "data_type": "string"
    },
    "risk_profile": {
      "description": "Investment risk profile",
      "data_type": "string"
    }
  },
  "custom_optional_fields": {
    "net_worth": {
      "description": "Estimated net worth",
      "data_type": "float"
    }
  },
  "custom_derived_fields": {
    "wealth_category": {
      "description": "Wealth category",
      "calculation": "'high' if net_worth > 1000000 else 'medium' if net_worth > 100000 else 'standard'",
      "source_fields": ["net_worth"],
      "data_type": "string"
    }
  }
}
```

### Multiple Sectors

Upload files for different sectors:
```bash
# Banking data
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@banking_data.csv" \
  -F "user_id=user_12345" \
  -F "sector=banking"

# Healthcare data
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@health_data.csv" \
  -F "user_id=user_12345" \
  -F "sector=healthcare"
```

Then extract with sector filtering:
```bash
# Extract banking persona
curl -X POST "http://localhost:8000/api/v1/persona/extract" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_12345", "sector": "banking"}'

# Extract healthcare persona
curl -X POST "http://localhost:8000/api/v1/persona/extract" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_12345", "sector": "healthcare"}'
```

## 🐛 Troubleshooting

### Server Won't Start

**Error**: `Address already in use`
```bash
# Find and kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use a different port
python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8001
```

### Swagger UI Not Loading

1. **Hard refresh**: `Ctrl+F5` (Windows) or `Cmd+Shift+R` (Mac)
2. **Clear cache**: Clear browser cache and try again
3. **Try different browser**: Chrome, Firefox, Safari
4. **Use curl**: API works even if Swagger UI doesn't load

### No Data Found

**Error**: `"data_available": false`

**Solution**: Upload files first or check data path
```bash
# Check what data exists
curl "http://localhost:8000/api/v1/persona/data/info?user_id=user_12345"

# Upload files
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@your_data.csv" \
  -F "user_id=user_12345"
```

### File Upload Fails

**Error**: File upload returns error

**Solutions**:
1. Check file format (CSV, JSON, PDF, TXT supported)
2. Check file size (large files may timeout)
3. Check file permissions
4. Verify server has write access to `raw_input/` directory

## 📝 Important Notes

### ✅ DO's

- **Start server ONCE**: One server runs all endpoints
- **Use Swagger UI**: Easiest way to test the API
- **Check health endpoint**: Verify service is ready
- **Upload files first**: Before creating extraction requests
- **Save request_id**: Needed for streaming results

### ❌ DON'Ts

- **Don't start multiple servers**: One server is enough
- **Don't forget user_id**: Required for user-isolated processing
- **Don't skip file upload**: Upload data before extraction
- **Don't close stream early**: Wait for "complete" event

## 🎉 Complete Example Workflow

```bash
# 1. Start server (in terminal 1)
cd lightning_extractor
python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000

# 2. Check health (in terminal 2)
curl http://localhost:8000/api/v1/persona/health

# 3. Upload files
curl -X POST "http://localhost:8000/api/v1/persona/upload" \
  -F "files=@raw_input/demo_client/demo_resource/user_12345/banking_customer_data.csv" \
  -F "files=@raw_input/demo_client/demo_resource/user_12345/banking_preferences.json" \
  -F "user_id=user_12345" \
  -F "sector=banking"

# 4. Create extraction request
curl -X POST "http://localhost:8000/api/v1/persona/extract" \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_intent": "persona",
    "user_id": "user_12345",
    "sector": "banking"
  }'

# 5. Stream results (use request_id from step 4)
curl -N "http://localhost:8000/api/v1/persona/stream/YOUR_REQUEST_ID"
```

## 🚀 You're Ready!

The API is now running and ready to:
- ✅ Accept file uploads
- ✅ Process persona extraction requests
- ✅ Stream real-time results
- ✅ Support user data isolation
- ✅ Handle multiple sectors

**Next Steps**:
1. Start the server: `python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000`
2. Open Swagger UI: `http://localhost:8000/docs`
3. Try the `/api/v1/persona/health` endpoint
4. Upload your data files
5. Create extraction requests
6. Watch the streaming results!

Happy extracting! 🎉