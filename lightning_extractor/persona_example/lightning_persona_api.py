#!/usr/bin/env python3
"""
Lightning Extractor Powered Persona API

Advanced API that uses the full lightning_extractor pipeline for complex scenarios:
- Multiple CSV files with relationships
- Long JSON conversations
- Mixed data types
- Derived insights and predictions
- Multi-agent orchestration

Usage:
    python lightning_persona_api.py
"""

import asyncio
import json
import tempfile
import time
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
import uvicorn

from lightning_persona_extractor import LightningPersonaExtractor, LIGHTNING_AVAILABLE


# Initialize FastAPI app
app = FastAPI(
    title="Lightning Persona Extraction API",
    description="Advanced persona extraction using lightning_extractor for complex multi-file scenarios",
    version="2.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the lightning extractor
if LIGHTNING_AVAILABLE:
    extractor = LightningPersonaExtractor()
    print("✅ Lightning Persona Extractor initialized")
else:
    extractor = None
    print("❌ Lightning extractor not available")


@app.on_event("startup")
async def startup_event():
    print("\n⚡ Lightning Persona Extraction API Started")
    print("=" * 60)
    print("📱 Web Interface: http://localhost:8001")
    print("📚 API Docs: http://localhost:8001/docs")
    print("🔧 Health Check: http://localhost:8001/health")
    if LIGHTNING_AVAILABLE:
        print("⚡ Lightning Extractor: ENABLED")
        print("🤖 Multi-Agent Orchestration: READY")
    else:
        print("❌ Lightning Extractor: DISABLED")
    print("=" * 60)


@app.get("/")
async def root():
    """Serve information about the lightning API."""
    return HTMLResponse(f"""
    <html>
        <head>
            <title>⚡ Lightning Persona Extraction API</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f7fa; }}
                .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
                .status {{ padding: 15px; border-radius: 8px; margin: 20px 0; }}
                .enabled {{ background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }}
                .disabled {{ background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }}
                .feature {{ background: #e7f3ff; padding: 15px; margin: 10px 0; border-radius: 8px; border-left: 4px solid #007bff; }}
                .endpoint {{ background: #f8f9fa; padding: 10px; margin: 5px 0; border-radius: 5px; font-family: monospace; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>⚡ Lightning Persona Extraction API</h1>
                <p>Advanced AI-powered persona extraction using the full lightning_extractor pipeline.</p>
                
                <div class="status {'enabled' if LIGHTNING_AVAILABLE else 'disabled'}">
                    <strong>Lightning Extractor Status:</strong> {'✅ ENABLED' if LIGHTNING_AVAILABLE else '❌ DISABLED'}
                </div>
                
                <h2>🚀 Advanced Features</h2>
                <div class="feature">
                    <strong>Multi-File Processing:</strong> Upload multiple CSV files, JSON conversations, PDFs simultaneously
                </div>
                <div class="feature">
                    <strong>Derived Insights:</strong> Cross-data correlation, behavioral predictions, segment classification
                </div>
                <div class="feature">
                    <strong>Multi-Agent Orchestration:</strong> Sophisticated AI pipeline with multiple specialized agents
                </div>
                <div class="feature">
                    <strong>Quality Scoring:</strong> Confidence metrics and data quality assessment
                </div>
                
                <h2>📡 API Endpoints</h2>
                <div class="endpoint">POST /extract-lightning - Advanced multi-file extraction</div>
                <div class="endpoint">POST /extract-batch - Batch processing multiple users</div>
                <div class="endpoint">GET /health - Service health check</div>
                <div class="endpoint">GET /docs - Interactive API documentation</div>
                
                <h2>🔗 Quick Links</h2>
                <p>
                    <a href="/docs">📚 API Documentation</a> | 
                    <a href="/health">🔧 Health Check</a>
                </p>
                
                <h2>💡 Usage Example</h2>
                <pre style="background: #f8f9fa; padding: 15px; border-radius: 5px; overflow-x: auto;">
curl -X POST "http://localhost:8001/extract-lightning" \\
  -F "files=@customer_data.csv" \\
  -F "files=@chat_logs.json" \\
  -F "files=@profile.pdf" \\
  -F "user_id=complex_user" \\
  -F "extraction_type=comprehensive"
                </pre>
            </div>
        </body>
    </html>
    """)


@app.get("/health")
async def health_check():
    """Health check with lightning extractor status."""
    return {
        "status": "healthy",
        "service": "lightning-persona-extraction-api",
        "version": "2.0.0",
        "timestamp": time.time(),
        "lightning_extractor": {
            "available": LIGHTNING_AVAILABLE,
            "orchestrator_ready": extractor.orchestrator is not None if extractor else False,
            "llm_provider": type(extractor.llm_provider).__name__ if extractor and extractor.llm_provider else None
        }
    }


@app.post("/extract-lightning")
async def extract_lightning_persona(
    files: List[UploadFile] = File(...),
    user_id: str = Form("lightning_user"),
    extraction_type: str = Form("comprehensive"),
    desired_fields: Optional[str] = Form(None),
    optional_fields: Optional[str] = Form(None),
    derived_fields: Optional[str] = Form(None)
):
    """
    Advanced persona extraction using lightning extractor with customizable schema.
    
    Args:
        files: Multiple uploaded files (CSV, JSON, PDF, etc.)
        user_id: User identifier for data organization
        extraction_type: Extraction complexity (basic, detailed, comprehensive)
        desired_fields: JSON string of required output fields (optional)
        optional_fields: JSON string of optional output fields (optional)
        derived_fields: JSON string of derived field calculations (optional)
    
    Returns:
        Advanced persona analysis with customizable output schema
        
    Example desired_fields:
    {
        "name": "string",
        "age": "integer", 
        "income_bracket": "string",
        "personality_type": "string"
    }
    
    Example optional_fields:
    {
        "email": "string",
        "phone": "string",
        "social_media": "array"
    }
    
    Example derived_fields:
    {
        "age_category": {
            "description": "Age category classification",
            "calculation": "'young' if age < 30 else 'adult' if age < 50 else 'senior'",
            "source_fields": ["age"]
        }
    }
    """
    if not LIGHTNING_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Lightning extractor not available. Please check configuration."
        )
    
    if not files:
        raise HTTPException(
            status_code=400,
            detail="At least one file must be provided"
        )
    
    if len(files) > 20:
        raise HTTPException(
            status_code=400,
            detail="Maximum 20 files allowed per request"
        )
    
    start_time = time.time()
    temp_files = []
    
    try:
        print(f"\n⚡ Lightning extraction request:")
        print(f"   📁 Files: {len(files)}")
        print(f"   👤 User: {user_id}")
        print(f"   🎯 Type: {extraction_type}")
        
        # Parse custom schema if provided
        custom_schema = None
        if desired_fields or optional_fields or derived_fields:
            custom_schema = {
                "desired_fields": json.loads(desired_fields) if desired_fields else None,
                "optional_fields": json.loads(optional_fields) if optional_fields else None,
                "derived_fields": json.loads(derived_fields) if derived_fields else None
            }
            print(f"   📋 Custom Schema: {len(custom_schema.get('desired_fields', {}))} required, "
                  f"{len(custom_schema.get('optional_fields', {}))} optional, "
                  f"{len(custom_schema.get('derived_fields', {}))} derived")
        
        # Save uploaded files temporarily
        file_paths = []
        for file in files:
            print(f"   📄 Processing: {file.filename} ({file.size} bytes)")
            
            # Validate file size
            if file.size > 50 * 1024 * 1024:  # 50MB limit
                raise HTTPException(
                    status_code=413,
                    detail=f"File {file.filename} exceeds 50MB limit"
                )
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                temp_files.append(tmp_file.name)
                file_paths.append(tmp_file.name)
        
        # Execute lightning extraction with custom schema
        result = await extractor.extract_complex_persona(
            files=file_paths,
            user_id=user_id,
            extraction_type=extraction_type,
            custom_schema=custom_schema
        )
        
        # Add API metadata
        api_processing_time = time.time() - start_time
        result["metadata"]["api_processing_time"] = api_processing_time
        result["metadata"]["api_version"] = "2.0.0"
        result["metadata"]["files_uploaded"] = [f.filename for f in files]
        result["metadata"]["custom_schema_used"] = custom_schema is not None
        
        print(f"   ✅ Lightning extraction completed in {api_processing_time:.2f}s")
        
        return result
        
    except HTTPException:
        raise
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid JSON in schema fields: {str(e)}"
        )
    except Exception as e:
        print(f"   ❌ Lightning extraction failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Lightning extraction failed: {str(e)}"
        )
    finally:
        # Clean up temporary files
        for temp_file in temp_files:
            try:
                Path(temp_file).unlink(missing_ok=True)
            except:
                pass


@app.post("/extract-batch-lightning")
async def extract_batch_lightning(
    files: List[UploadFile] = File(...),
    user_ids: str = Form(...),  # Comma-separated user IDs
    extraction_type: str = Form("detailed")
):
    """
    Batch lightning extraction for multiple users.
    
    Args:
        files: Files to process (will be distributed among users)
        user_ids: Comma-separated list of user IDs
        extraction_type: Extraction complexity level
    
    Returns:
        Batch results for all users
    """
    if not LIGHTNING_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Lightning extractor not available"
        )
    
    user_list = [uid.strip() for uid in user_ids.split(",")]
    
    if len(user_list) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 users allowed per batch"
        )
    
    print(f"\n📦 Lightning batch extraction:")
    print(f"   👥 Users: {len(user_list)}")
    print(f"   📁 Files: {len(files)}")
    
    results = []
    files_per_user = len(files) // len(user_list)
    
    for i, user_id in enumerate(user_list):
        try:
            # Assign files to user
            start_idx = i * files_per_user
            end_idx = start_idx + files_per_user if i < len(user_list) - 1 else len(files)
            user_files = files[start_idx:end_idx]
            
            if user_files:
                # Process files for this user
                result = await extract_lightning_persona(
                    files=user_files,
                    user_id=user_id,
                    extraction_type=extraction_type
                )
                result["batch_info"] = {
                    "user_index": i,
                    "files_assigned": len(user_files)
                }
                results.append(result)
            
        except Exception as e:
            print(f"   ❌ Failed for user {user_id}: {e}")
            results.append({
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "batch_info": {"user_index": i, "files_assigned": 0}
            })
    
    successful = sum(1 for r in results if r.get("success", False))
    
    return {
        "batch_results": results,
        "summary": {
            "total_users": len(user_list),
            "successful": successful,
            "failed": len(user_list) - successful,
            "extraction_type": extraction_type
        }
    }


@app.get("/schema-examples")
async def get_schema_examples():
    """Get examples of custom schema configurations."""
    return {
        "basic_example": {
            "desired_fields": {
                "name": "string",
                "age": "integer",
                "occupation": "string",
                "location": "string"
            },
            "optional_fields": {
                "email": "string",
                "phone": "string"
            }
        },
        "banking_example": {
            "desired_fields": {
                "customer_name": "string",
                "age_bracket": "string",
                "income_range": "string",
                "risk_profile": "string",
                "investment_goals": "array"
            },
            "optional_fields": {
                "credit_score": "integer",
                "existing_products": "array",
                "preferred_contact": "string"
            },
            "derived_fields": {
                "customer_segment": {
                    "description": "Customer segment classification",
                    "calculation": "'premium' if income_range == 'high' else 'standard'",
                    "source_fields": ["income_range"]
                },
                "age_category": {
                    "description": "Age category for marketing",
                    "calculation": "'young' if age < 35 else 'mature'",
                    "source_fields": ["age"]
                }
            }
        },
        "healthcare_example": {
            "desired_fields": {
                "patient_id": "string",
                "age": "integer",
                "medical_conditions": "array",
                "medications": "array",
                "lifestyle_factors": "object"
            },
            "optional_fields": {
                "insurance_provider": "string",
                "emergency_contact": "string",
                "preferred_language": "string"
            },
            "derived_fields": {
                "risk_level": {
                    "description": "Health risk assessment",
                    "calculation": "'high' if len(medical_conditions) > 3 else 'low'",
                    "source_fields": ["medical_conditions"]
                }
            }
        },
        "ecommerce_example": {
            "desired_fields": {
                "customer_name": "string",
                "purchase_history": "array",
                "product_preferences": "array",
                "spending_behavior": "object"
            },
            "optional_fields": {
                "loyalty_status": "string",
                "referral_source": "string",
                "social_media": "array"
            },
            "derived_fields": {
                "customer_value": {
                    "description": "Customer lifetime value category",
                    "calculation": "'high_value' if total_spent > 1000 else 'regular'",
                    "source_fields": ["purchase_history"]
                },
                "engagement_level": {
                    "description": "Customer engagement classification",
                    "calculation": "'active' if recent_purchases > 0 else 'inactive'",
                    "source_fields": ["purchase_history"]
                }
            }
        },
        "usage_instructions": {
            "how_to_use": "Pass the desired_fields, optional_fields, and derived_fields as JSON strings in the API request",
            "field_types": [
                "string - Text data",
                "integer - Numeric data", 
                "array - List of items",
                "object - Nested data structure",
                "boolean - True/false values"
            ],
            "derived_field_format": {
                "field_name": {
                    "description": "Human readable description",
                    "calculation": "Simple calculation logic",
                    "source_fields": ["list", "of", "source", "fields"]
                }
            }
        }
    }


@app.get("/compare-methods")
async def compare_extraction_methods():
    """Compare simple vs lightning extraction capabilities."""
    return {
        "simple_extractor": {
            "features": [
                "Single file processing",
                "Basic persona extraction", 
                "Direct LLM calls",
                "Simple file organization"
            ],
            "best_for": "Quick, single-file persona extraction",
            "processing_time": "2-8 seconds",
            "complexity": "Low",
            "custom_schema": False
        },
        "lightning_extractor": {
            "features": [
                "Multi-file processing",
                "Cross-data correlation",
                "Derived insights calculation",
                "Multi-agent orchestration",
                "Quality scoring",
                "Behavioral predictions",
                "Segment classification",
                "Advanced data validation",
                "Custom output schemas",
                "Derived field calculations"
            ],
            "best_for": "Complex multi-source persona analysis with custom requirements",
            "processing_time": "10-60 seconds",
            "complexity": "High",
            "available": LIGHTNING_AVAILABLE,
            "custom_schema": True
        }
    }


def run_lightning_server():
    """Run the lightning-powered API server."""
    print("⚡ Starting Lightning Persona Extraction API...")
    uvicorn.run(
        "lightning_persona_api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    run_lightning_server()