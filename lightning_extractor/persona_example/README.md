# 🎯 Persona Extractor - Clean & Simple

A consolidated, no-nonsense persona extraction system that provides **real AI-powered extraction** from your data files. No mock responses, no over-engineering - just clean, working persona extraction.

## ✨ Features

- **Real Extraction**: Uses actual LLM providers for genuine persona insights
- **Multiple Formats**: Supports PDF, CSV, JSON, and text files
- **Clean Interface**: Simple web UI and CLI tools
- **No Mock Data**: Extracts real information from your actual data
- **User Isolation**: Organizes data by user for privacy and organization
- **Batch Processing**: Handle multiple files at once

## 🚀 Quick Start

### 1. Use Existing Virtual Environment

The project already has a configured virtual environment with all dependencies:

```bash
cd lightning_extractor/persona_example

# Option 1: Use the startup script
./start_server.sh

# Option 2: Manual activation
source ../../venv/bin/activate
python persona_api.py
```

### 2. Open Web Interface

Visit: http://localhost:8000

### 3. Upload Your Data

- Drag & drop your PDF, CSV, or JSON file
- Click "Extract Persona" 
- Get real insights from your data using OpenRouter!

## 📋 Supported File Types

| Format | Description | Example Use Case |
|--------|-------------|------------------|
| **PDF** | Documents, resumes, profiles | Personal documents, user profiles |
| **CSV** | Structured data with headers | Customer data, survey responses |
| **JSON** | Structured data objects | API responses, user records |
| **TXT** | Plain text files | Notes, descriptions, feedback |

## 🛠️ Usage Examples

### Web Interface
1. Open http://localhost:8000
2. Upload your file
3. Click "Extract Persona"
4. View detailed results

### Command Line
```bash
# Extract from PDF
python persona_extractor.py --file path/to/document.pdf

# Extract from JSON data
python persona_extractor.py --data '{"name": "John", "age": 30, "interests": ["tech", "sports"]}'

# Specify user ID for organization
python persona_extractor.py --file data.csv --user-id john_doe
```

### API Endpoints

```bash
# Extract from file
curl -X POST http://localhost:8000/extract \
  -F "file=@your_file.pdf" \
  -F "user_id=test_user"

# Extract from JSON data
curl -X POST http://localhost:8000/extract \
  -F "data={\"name\": \"Sarah\", \"age\": 28}" \
  -F "user_id=test_user"

# Batch processing
curl -X POST http://localhost:8000/extract-batch \
  -F "files=@file1.pdf" \
  -F "files=@file2.csv" \
  -F "user_id=batch_user"
```

## 📊 Output Format

The system extracts comprehensive persona information:

```json
{
  "success": true,
  "persona": {
    "demographics": {
      "age_group": "25-35",
      "income_level": "Upper middle class",
      "education": "Bachelor's degree",
      "occupation": "Software Engineer"
    },
    "preferences": {
      "communication_style": "Digital-first",
      "interests": ["Technology", "Fitness", "Travel"],
      "values": ["Innovation", "Work-life balance"]
    },
    "behaviors": {
      "spending_patterns": "Tech-savvy spender",
      "decision_making": "Research-driven",
      "technology_usage": "Early adopter"
    }
  },
  "context": {
    "goals": ["Career advancement", "Financial security"],
    "pain_points": ["Time management", "Work stress"],
    "motivations": ["Professional growth", "Innovation"],
    "needs": ["Efficient tools", "Learning opportunities"]
  },
  "metadata": {
    "extraction_method": "llm_real",
    "data_type": "pdf",
    "processing_time": "2.1s"
  }
}
```

## 🔧 Configuration

### LLM Provider Setup

The system automatically detects and uses available LLM providers in this priority order:

1. **OpenRouter** (Recommended) - Access to multiple models through one API
2. **Groq** - Fast inference with Llama models
3. **Anthropic** - Claude models
4. **OpenAI** - GPT models

To ensure real extraction (not fallback):

1. **OpenRouter Setup** (Recommended):
   ```bash
   # Add to your .env file
   OPENROUTER_API_KEY=your-openrouter-api-key-here
   ```
   - Get your API key from: https://openrouter.ai/
   - Provides access to many models including free options
   - Uses Llama 3.1 8B (free) by default

2. **Alternative Providers**:
   ```bash
   # Groq (fast, free tier available)
   GROQ_API_KEY=your-groq-api-key-here
   
   # Anthropic Claude
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   
   # OpenAI
   OPENAI_API_KEY=sk-your-openai-key-here
   ```

### Data Organization

Files are automatically organized by user and type:
```
data/
├── persona_client/
│   └── persona_extraction/
│       └── user_123/
│           ├── pdf/
│           ├── csv/
│           └── json/
```

## 🎯 Key Differences from Previous Versions

### ✅ What's Fixed
- **No Mock Responses**: Real extraction from your actual data
- **Single Location**: Everything consolidated in one folder
- **Clean Architecture**: No over-engineering or multiple services
- **Real LLM Integration**: Uses actual AI providers for extraction
- **Simple Interface**: Clean, intuitive web UI

### ❌ What's Removed
- Mock data generators
- Multiple scattered services
- Over-engineered abstractions
- Fake responses
- Unnecessary complexity

## 🚨 Troubleshooting

### Getting Mock Responses?
- Check that your LLM provider is properly configured
- Verify the lightning_extractor `.env` file has valid API keys
- The system falls back to basic extraction if LLM is unavailable

### File Upload Issues?
- Ensure file size is under 10MB
- Check file format is supported (PDF, CSV, JSON, TXT)
- Verify file is not corrupted

### API Not Starting?
- Check port 8000 is available
- Install required dependencies: `pip install fastapi uvicorn`
- Run from the correct directory: `lightning_extractor/persona_example/`

## 📝 Development

### Project Structure
```
lightning_extractor/persona_example/
├── persona_extractor.py    # Core extraction logic
├── persona_api.py          # FastAPI server
├── persona_ui.html         # Web interface
├── README.md              # This file
└── data/                  # User data storage
```

### Adding New Features
1. Modify `persona_extractor.py` for core functionality
2. Update `persona_api.py` for API endpoints
3. Enhance `persona_ui.html` for UI features

## 🤝 Support

This is a clean, consolidated solution focused on real persona extraction. If you encounter issues:

1. Check the troubleshooting section above
2. Verify your LLM provider configuration
3. Ensure all dependencies are installed
4. Check the console output for detailed error messages

---

**No more mock responses. No more scattered files. Just clean, working persona extraction.** 🎯