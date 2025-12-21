# 🔄 Quick Replit Deployment

## Instant 2-Minute Setup

1. **Go to Replit**: [replit.com](https://replit.com)

2. **Import Project**:
   - Click "Create Repl"
   - Select "Import from GitHub"
   - Enter your repository URL
   - Click "Import from GitHub"

3. **Set API Keys**:
   - Click the 🔒 "Secrets" tab (left sidebar)
   - Add these secrets:
     ```
     OPENROUTER_API_KEY = your_actual_key
     LLM_PROVIDER = openrouter
     LLM_MODEL = anthropic/claude-3-haiku
     ```

4. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Run Your API**:
   ```bash
   python lightning_persona_api.py
   ```

6. **Access Your API**:
   - Replit will show a web view
   - Your API will be at the provided URL
   - Add `/docs` to see the Swagger interface

## Test Your Deployment

Once running, test with:
```bash
curl https://your-replit-url.com/health
```

Should return:
```json
{
  "status": "healthy",
  "service": "lightning-persona-extraction-api",
  "lightning_extractor": {
    "available": true
  }
}
```

## Upload Test Files

1. Go to `https://your-url.com/docs`
2. Try the `/extract-lightning` endpoint
3. Upload files from `persona_test_data/user_01/`
4. Set `user_id` to `test_user_001`
5. Set `extraction_type` to `comprehensive`

Your API is now live and accessible from anywhere! 🎉