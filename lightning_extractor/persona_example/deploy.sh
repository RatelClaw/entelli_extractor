#!/bin/bash

# Lightning Persona API Deployment Script
echo "🚀 Lightning Persona API Deployment Helper"
echo "=========================================="

# Check if we're in the right directory
if [ ! -f "lightning_persona_api.py" ]; then
    echo "❌ Error: Please run this script from the persona_example directory"
    exit 1
fi

echo "📋 Available deployment options:"
echo "1. Railway (Recommended)"
echo "2. Render" 
echo "3. Fly.io"
echo "4. Replit"
echo "5. Local testing"

read -p "Choose deployment option (1-5): " choice

case $choice in
    1)
        echo "🚂 Railway Deployment"
        echo "1. Go to https://railway.app"
        echo "2. Connect your GitHub account"
        echo "3. Click 'New Project' → 'Deploy from GitHub repo'"
        echo "4. Select your repository"
        echo "5. Set environment variables in Railway dashboard:"
        echo "   - OPENROUTER_API_KEY=your_key"
        echo "   - LLM_PROVIDER=openrouter"
        echo "   - LLM_MODEL=anthropic/claude-3-haiku"
        echo ""
        echo "📝 Don't forget to get your API key from https://openrouter.ai"
        ;;
    2)
        echo "🎨 Render Deployment"
        echo "1. Go to https://render.com"
        echo "2. Connect your GitHub account"
        echo "3. Click 'New' → 'Web Service'"
        echo "4. Select your repository"
        echo "5. Render will use the render.yaml configuration"
        echo "6. Set environment variables in Render dashboard"
        ;;
    3)
        echo "🪰 Fly.io Deployment"
        if ! command -v flyctl &> /dev/null; then
            echo "Installing Fly CLI..."
            curl -L https://fly.io/install.sh | sh
        fi
        echo "Run these commands:"
        echo "fly auth login"
        echo "fly launch --copy-config --name lightning-persona-api"
        echo "fly secrets set OPENROUTER_API_KEY=your_key"
        echo "fly deploy"
        ;;
    4)
        echo "🔄 Replit Deployment"
        echo "1. Go to https://replit.com"
        echo "2. Click 'Create Repl' → 'Import from GitHub'"
        echo "3. Enter your repository URL"
        echo "4. Create .env file with your API keys"
        echo "5. Run: python lightning_persona_api.py"
        ;;
    5)
        echo "🏠 Local Testing"
        echo "Installing dependencies..."
        pip install -r requirements.txt
        echo ""
        echo "Starting local server..."
        python lightning_persona_api.py
        ;;
    *)
        echo "❌ Invalid option"
        exit 1
        ;;
esac

echo ""
echo "✅ Deployment guide complete!"
echo "📚 For detailed instructions, see DEPLOYMENT_GUIDE.md"