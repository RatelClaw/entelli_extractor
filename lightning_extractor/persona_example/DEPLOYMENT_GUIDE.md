# 🚀 Lightning Persona API Deployment Guide

## Quick Deployment Options

### 1. Railway (Recommended) ⭐

**Step 1: Prepare Your Code**
```bash
cd lightning_extractor/persona_example
```

**Step 2: Deploy to Railway**
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Click "New Project" → "Deploy from GitHub repo"
4. Select your repository
5. Railway will auto-detect the `railway.json` and deploy

**Step 3: Set Environment Variables**
In Railway dashboard:
- Go to your project → Variables
- Add your API keys:
```
OPENROUTER_API_KEY=your_key_here
LLM_PROVIDER=openrouter
LLM_MODEL=anthropic/claude-3-haiku
```

**Step 4: Access Your API**
- Railway will provide a URL like: `https://your-app.railway.app`
- API docs: `https://your-app.railway.app/docs`

---

### 2. Render

**Step 1: Create render.yaml** (Already created)

**Step 2: Deploy**
1. Go to [render.com](https://render.com)
2. Connect your GitHub account
3. Click "New" → "Web Service"
4. Select your repository
5. Render will use the `render.yaml` configuration

**Step 3: Set Environment Variables**
In Render dashboard → Environment:
```
OPENROUTER_API_KEY=your_key_here
LLM_PROVIDER=openrouter
LLM_MODEL=anthropic/claude-3-haiku
```

---

### 3. Fly.io

**Step 1: Install Fly CLI**
```bash
# macOS
brew install flyctl

# Or download from https://fly.io/docs/getting-started/installing-flyctl/
```

**Step 2: Login and Deploy**
```bash
cd lightning_extractor/persona_example
fly auth login
fly launch --copy-config --name lightning-persona-api
fly deploy
```

**Step 3: Set Secrets**
```bash
fly secrets set OPENROUTER_API_KEY=your_key_here
fly secrets set LLM_PROVIDER=openrouter
fly secrets set LLM_MODEL=anthropic/claude-3-haiku
```

---

### 4. Replit (Quick Testing)

**Step 1: Create New Repl**
1. Go to [replit.com](https://replit.com)
2. Click "Create Repl" → "Import from GitHub"
3. Enter your repository URL

**Step 2: Configure**
- Create `.env` file with your API keys
- Install dependencies: `pip install -r requirements.txt`

**Step 3: Run**
```bash
python lightning_persona_api.py
```

---

## 🔑 Getting API Keys

### OpenRouter (Recommended)
1. Go to [openrouter.ai](https://openrouter.ai)
2. Sign up and get API key
3. Access to Claude, GPT, Llama models
4. Pay-per-use pricing

### Groq (Fast & Free Tier)
1. Go to [groq.com](https://groq.com)
2. Sign up for free tier
3. Fast inference with Llama models

### OpenAI
1. Go to [platform.openai.com](https://platform.openai.com)
2. Create account and add billing
3. Generate API key

---

## 🧪 Testing Your Deployed API

### 1. Health Check
```bash
curl https://your-deployed-url.com/health
```

### 2. Upload Test Files
```bash
curl -X POST "https://your-deployed-url.com/extract-lightning" \
  -F "files=@persona_test_data/user_01/customer_profile.json" \
  -F "user_id=test_user_001" \
  -F "extraction_type=comprehensive"
```

### 3. Web Interface
Visit: `https://your-deployed-url.com/docs`

---

## 📊 Monitoring & Logs

### Railway
- Dashboard → Deployments → View Logs
- Metrics tab for usage stats

### Render  
- Dashboard → Logs tab
- Metrics for performance monitoring

### Fly.io
```bash
fly logs
fly status
```

---

## 🔧 Troubleshooting

### Common Issues

**1. Build Failures**
- Check requirements.txt has all dependencies
- Ensure Python version compatibility

**2. API Key Errors**
- Verify environment variables are set
- Check API key validity

**3. Memory Issues**
- Reduce file size limits
- Use lighter LLM models

**4. Timeout Errors**
- Increase timeout settings
- Use faster models (Groq)

### Debug Commands
```bash
# Check logs
fly logs --app your-app-name

# Railway logs in dashboard
# Render logs in dashboard

# Test locally first
python lightning_persona_api.py
```

---

## 💡 Production Tips

### 1. Performance
- Use Groq for fastest inference
- Set appropriate file size limits
- Enable request caching

### 2. Security
- Use environment variables for secrets
- Enable CORS only for trusted domains
- Add rate limiting

### 3. Monitoring
- Set up health check alerts
- Monitor API usage and costs
- Track error rates

### 4. Scaling
- Railway: Auto-scales based on traffic
- Render: Upgrade to paid for better performance
- Fly.io: Configure auto-scaling

---

## 🌐 Custom Domain (Optional)

### Railway
1. Go to Settings → Domains
2. Add your custom domain
3. Update DNS records

### Render
1. Go to Settings → Custom Domains
2. Add domain and verify

### Fly.io
```bash
fly certs add your-domain.com
```

---

## 📱 API Usage Examples

Once deployed, your API will be available at your deployment URL. Users can:

1. **Upload files via web interface**: `https://your-url.com/docs`
2. **Make API calls programmatically**:
```python
import requests

url = "https://your-deployed-url.com/extract-lightning"
files = {"files": open("customer_data.csv", "rb")}
data = {"user_id": "test_001", "extraction_type": "comprehensive"}

response = requests.post(url, files=files, data=data)
result = response.json()
```

3. **Test with curl**:
```bash
curl -X POST "https://your-url.com/extract-lightning" \
  -F "files=@test_data.csv" \
  -F "user_id=api_test" \
  -F "extraction_type=comprehensive"
```

Your API is now accessible from anywhere! 🎉