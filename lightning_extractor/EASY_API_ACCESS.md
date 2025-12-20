# 🚀 Easy API Access - Multiple Ways to Use Your SSE Server

Your Persona Extraction API with Server-Sent Events is **100% functional**! Here are **4 easy ways** to use it without relying on Swagger UI.

## 🌐 **Option 1: Web Browser Interface (Easiest)**

**Open this file in your browser:**
```
file:///path/to/lightning_extractor/web_interface.html
```

Or simply **double-click** `web_interface.html` to open it in your default browser.

**Features:**
- ✅ **Visual interface** - No command line needed
- ✅ **Real-time SSE streaming** - Watch results live
- ✅ **Quick tests** - Health check, data info, quick extracts
- ✅ **Custom requests** - Build your own extraction requests
- ✅ **Auto-fill streaming** - Request IDs automatically filled
- ✅ **Works offline** - No internet required

## 🐍 **Option 2: Python Interactive Client**

**Run the interactive Python client:**
```bash
cd lightning_extractor
python3 interactive_client.py
```

**Features:**
- ✅ **Menu-driven interface** - Easy to navigate
- ✅ **Real-time streaming** - See SSE results in terminal
- ✅ **Pre-built examples** - Banking, healthcare, custom
- ✅ **Full demo mode** - Extract + stream in one go
- ✅ **Error handling** - Clear error messages

**Example session:**
```
🚀 Persona Extraction API - Interactive Client
============================================================

📋 Available Options:
1. Health Check
2. Check Data Info
3. Quick Persona Extract (Banking)
4. Quick Persona Extract (Healthcare)
5. Custom Persona Extract
6. Stream Results
7. Full Demo (Extract + Stream)
0. Exit

👉 Enter your choice (0-7): 7
```

## 💻 **Option 3: Command Line Scripts**

**Run the example script:**
```bash
cd lightning_extractor
./api_examples.sh
```

**Or use the quick test:**
```bash
cd lightning_extractor
./quick_test.sh
```

**Features:**
- ✅ **Complete examples** - All API endpoints covered
- ✅ **Copy-paste ready** - Use commands directly
- ✅ **Colored output** - Easy to read results
- ✅ **Error handling** - Clear success/failure indicators

## 🔧 **Option 4: Direct curl Commands**

**Health Check:**
```bash
curl http://localhost:8000/api/v1/persona/health
```

**Create Extraction:**
```bash
curl -X POST http://localhost:8000/api/v1/persona/extract \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_intent": "persona",
    "user_id": "user_12345",
    "sector": "banking",
    "required_fields": ["name", "age", "user_persona", "user_context"],
    "optional_fields": ["email", "occupation", "location"]
  }'
```

**Stream Results (replace REQUEST_ID):**
```bash
curl -N http://localhost:8000/api/v1/persona/stream/REQUEST_ID
```

## 📊 **What Each Tool Does**

| Tool | Best For | Features |
|------|----------|----------|
| **web_interface.html** | Visual users | Browser UI, real-time streaming, no setup |
| **interactive_client.py** | Python users | Menu-driven, full demo mode, terminal streaming |
| **api_examples.sh** | Command line users | All examples, copy-paste ready, colored output |
| **Direct curl** | Quick testing | Minimal, fast, scriptable |

## 🎯 **Quick Start (Choose One)**

### **For Visual Users:**
1. Double-click `web_interface.html`
2. Click "Test Health Endpoint"
3. Try "Quick Extract" with `user_12345`
4. Watch real-time streaming results!

### **For Python Users:**
1. Run: `python3 interactive_client.py`
2. Choose option `7` (Full Demo)
3. Enter `user_12345` as User ID
4. Watch streaming results in terminal!

### **For Command Line Users:**
1. Run: `./quick_test.sh`
2. Watch automatic extract + stream demo!

## 🔍 **Troubleshooting**

### **Server Not Running?**
```bash
cd lightning_extractor
python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000
```

### **Permission Denied on Scripts?**
```bash
chmod +x api_examples.sh
chmod +x quick_test.sh
```

### **Python Module Errors?**
```bash
# Make sure you're in the right directory
cd lightning_extractor

# Check if requests is installed
python3 -c "import requests; print('✅ requests available')"
```

## 🎉 **Your API is Working Perfectly!**

**All endpoints tested and confirmed working:**
- ✅ Health checks
- ✅ Data information
- ✅ Persona extraction (user-isolated & general)
- ✅ Real-time SSE streaming
- ✅ Custom field support
- ✅ Error handling and fallback

**The Swagger UI issue is just a browser display problem - your API backend is 100% functional!**

## 🚀 **Next Steps**

1. **Choose your preferred tool** from the options above
2. **Test the API** with your own data
3. **Upload files** using the web interface or curl
4. **Create custom extractions** with your own field requirements
5. **Watch real-time streaming** results

**Happy extracting!** 🎯