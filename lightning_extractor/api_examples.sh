#!/bin/bash

# Persona Extraction API - Example Commands
# Make sure your server is running: python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000

BASE_URL="http://localhost:8000"

echo "🚀 Persona Extraction API - Example Commands"
echo "=============================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

function print_header() {
    echo -e "\n${BLUE}$1${NC}"
    echo "----------------------------------------"
}

function print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

function print_error() {
    echo -e "${RED}❌ $1${NC}"
}

function print_info() {
    echo -e "${YELLOW}ℹ️  $1${NC}"
}

# Function to make API calls with error handling
function api_call() {
    local method=$1
    local endpoint=$2
    local data=$3
    local description=$4
    
    print_info "Testing: $description"
    echo "Command: curl -X $method $BASE_URL$endpoint"
    
    if [ -n "$data" ]; then
        echo "Data: $data"
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$BASE_URL$endpoint" \
                   -H "Content-Type: application/json" \
                   -d "$data")
    else
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$BASE_URL$endpoint")
    fi
    
    # Extract HTTP status code (last line)
    http_code=$(echo "$response" | tail -n1)
    # Extract response body (all but last line)
    response_body=$(echo "$response" | sed '$d')
    
    if [ "$http_code" -eq 200 ]; then
        print_success "Success (HTTP $http_code)"
        echo "$response_body" | python3 -m json.tool 2>/dev/null || echo "$response_body"
    else
        print_error "Failed (HTTP $http_code)"
        echo "$response_body"
    fi
    
    echo ""
}

# 1. Health Checks
print_header "1. Health Checks"

api_call "GET" "/health" "" "Main API Health Check"
api_call "GET" "/api/v1/persona/health" "" "Persona Service Health Check"

# 2. Data Information
print_header "2. Data Information"

api_call "GET" "/api/v1/persona/data/info" "" "General Data Info"
api_call "GET" "/api/v1/persona/data/info?user_id=user_12345" "" "User-Specific Data Info"

# 3. Persona Extraction Examples
print_header "3. Persona Extraction Examples"

# Banking persona extraction
banking_request='{
  "extraction_intent": "persona",
  "user_id": "user_12345",
  "sector": "banking",
  "required_fields": ["name", "age", "user_persona", "user_context"],
  "optional_fields": ["email", "occupation", "location", "key_interests"]
}'

api_call "POST" "/api/v1/persona/extract" "$banking_request" "Banking Persona Extraction (User-Specific)"

# Healthcare persona extraction
healthcare_request='{
  "extraction_intent": "persona",
  "user_id": "user_12345",
  "sector": "healthcare",
  "required_fields": ["name", "age", "user_persona", "user_context"],
  "optional_fields": ["email", "occupation", "health_profile"]
}'

api_call "POST" "/api/v1/persona/extract" "$healthcare_request" "Healthcare Persona Extraction (User-Specific)"

# General persona extraction (no user_id)
general_request='{
  "extraction_intent": "persona",
  "sector": "banking",
  "required_fields": ["name", "age", "user_persona", "user_context"],
  "optional_fields": ["email", "occupation", "location"]
}'

api_call "POST" "/api/v1/persona/extract" "$general_request" "General Persona Extraction (All Users)"

# 4. Custom Fields Example
print_header "4. Custom Fields Example"

custom_request='{
  "extraction_intent": "persona",
  "user_id": "user_12345",
  "sector": "banking",
  "custom_required_fields": {
    "customer_id": {
      "description": "Unique customer identifier",
      "data_type": "string"
    },
    "risk_profile": {
      "description": "Investment risk tolerance",
      "data_type": "string"
    }
  },
  "custom_optional_fields": {
    "net_worth": {
      "description": "Estimated net worth",
      "data_type": "float"
    },
    "investment_goals": {
      "description": "Investment objectives",
      "data_type": "list"
    }
  }
}'

api_call "POST" "/api/v1/persona/extract" "$custom_request" "Custom Fields Persona Extraction"

# 5. Interactive Streaming Example
print_header "5. Server-Sent Events (SSE) Streaming"

print_info "To test streaming, first create an extraction request and get the request_id:"
echo "1. Run one of the extraction commands above"
echo "2. Copy the request_id from the response"
echo "3. Use this command to stream results:"
echo ""
echo -e "${YELLOW}curl -N $BASE_URL/api/v1/persona/stream/YOUR_REQUEST_ID${NC}"
echo ""
print_info "Example streaming command:"
echo -e "${YELLOW}curl -N $BASE_URL/api/v1/persona/stream/abc-123-def-456${NC}"

# 6. Documentation Endpoints
print_header "6. API Documentation"

print_info "Available documentation endpoints:"
echo "• OpenAPI Schema: $BASE_URL/openapi.json"
echo "• Swagger UI: $BASE_URL/docs"
echo "• ReDoc: $BASE_URL/redoc"

# 7. Quick Test Function
print_header "7. Quick Test Function"

echo "#!/bin/bash" > quick_test.sh
echo "# Quick test function - saves request_id for streaming" >> quick_test.sh
echo "" >> quick_test.sh
echo "BASE_URL=\"http://localhost:8000\"" >> quick_test.sh
echo "" >> quick_test.sh
echo "# Create extraction request" >> quick_test.sh
echo "echo \"Creating persona extraction request...\"" >> quick_test.sh
echo "response=\$(curl -s -X POST \"\$BASE_URL/api/v1/persona/extract\" \\" >> quick_test.sh
echo "  -H \"Content-Type: application/json\" \\" >> quick_test.sh
echo "  -d '$banking_request')" >> quick_test.sh
echo "" >> quick_test.sh
echo "echo \"Response: \$response\"" >> quick_test.sh
echo "" >> quick_test.sh
echo "# Extract request_id" >> quick_test.sh
echo "request_id=\$(echo \"\$response\" | python3 -c \"import sys, json; print(json.load(sys.stdin)['request_id'])\" 2>/dev/null)" >> quick_test.sh
echo "" >> quick_test.sh
echo "if [ -n \"\$request_id\" ]; then" >> quick_test.sh
echo "  echo \"\"" >> quick_test.sh
echo "  echo \"Starting stream for request: \$request_id\"" >> quick_test.sh
echo "  echo \"Press Ctrl+C to stop streaming\"" >> quick_test.sh
echo "  echo \"\"" >> quick_test.sh
echo "  curl -N \"\$BASE_URL/api/v1/persona/stream/\$request_id\"" >> quick_test.sh
echo "else" >> quick_test.sh
echo "  echo \"Failed to extract request_id from response\"" >> quick_test.sh
echo "fi" >> quick_test.sh

chmod +x quick_test.sh

print_success "Created quick_test.sh script!"
print_info "Run './quick_test.sh' for a complete extract + stream demo"

print_header "🎉 All Examples Complete!"

echo "📋 Summary of available tools:"
echo "• api_examples.sh - This script with all examples"
echo "• quick_test.sh - Quick extract + stream demo"
echo "• interactive_client.py - Python interactive client"
echo "• web_interface.html - Web browser interface"
echo ""
print_info "Choose the tool that works best for you!"