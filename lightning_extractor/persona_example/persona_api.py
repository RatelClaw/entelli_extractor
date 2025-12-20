#!/usr/bin/env python3
"""
Clean Persona Extraction API

A simple, consolidated API that provides real persona extraction without mock responses.
Integrates with the lightning_extractor system for actual AI-powered extraction.

Usage:
    python persona_api.py
    
Then open persona_ui.html in your browser or use the API directly:
    curl -X POST http://localhost:8000/extract -F "file=@your_file.pdf"
"""

import asyncio
import json
import tempfile
import time
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from persona_extractor import PersonaExtractor


# Initialize FastAPI app
app = FastAPI(
    title="Persona Extraction API",
    description="Clean, simple persona extraction from data files",
    version="1.0.0"
)

# Enable CORS for web interface
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the extractor
extractor = PersonaExtractor()

# Startup message
@app.on_event("startup")
async def startup_event():
    print("\n🎯 Persona Extraction API Started")
    print("=" * 50)
    print("📱 Web Interface: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("🔧 Health Check: http://localhost:8000/health")
    print("=" * 50)


@app.get("/")
async def root():
    """Serve the web interface."""
    try:
        ui_path = Path(__file__).parent / "persona_ui.html"
        if ui_path.exists():
            return FileResponse(ui_path)
        else:
            return HTMLResponse("""
            <html>
                <body>
                    <h1>🎯 Persona Extraction API</h1>
                    <p>API is running! Visit <a href="/docs">/docs</a> for API documentation.</p>
                    <p>Upload a file to extract persona information:</p>
                    <form action="/extract" method="post" enctype="multipart/form-data">
                        <input type="file" name="file" accept=".pdf,.csv,.json" required>
                        <button type="submit">Extract Persona</button>
                    </form>
                </body>
            </html>
            """)
    except Exception as e:
        return HTMLResponse(f"<h1>Error loading interface: {e}</h1>")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "persona-extraction-api",
        "version": "1.0.0",
        "timestamp": time.time(),
        "extractor_ready": extractor is not None
    }


@app.post("/extract")
async def extract_persona(
    file: Optional[UploadFile] = File(None),
    data: Optional[str] = Form(None),
    user_id: str = Form("api_user")
):
    """
    Extract persona from uploaded file or JSON data.
    
    Args:
        file: Uploaded file (PDF, CSV, JSON)
        data: JSON string data (alternative to file)
        user_id: User identifier for data organization
    
    Returns:
        Extracted persona and context information
    """
    start_time = time.time()
    
    try:
        if not file and not data:
            raise HTTPException(
                status_code=400,
                detail="Either 'file' or 'data' must be provided"
            )
        
        print(f"\n🔍 Processing extraction request for user: {user_id}")
        
        if file:
            print(f"📄 File: {file.filename} ({file.size} bytes)")
            
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                tmp_file_path = tmp_file.name
            
            try:
                # Extract from file
                result = await extractor.extract_from_file(tmp_file_path, user_id)
            finally:
                # Clean up temporary file
                Path(tmp_file_path).unlink(missing_ok=True)
        
        else:
            print(f"📝 JSON data: {len(data)} characters")
            # Extract from JSON data
            result = await extractor.extract_from_data(data, user_id)
        
        # Add processing time to metadata
        processing_time = time.time() - start_time
        if "metadata" not in result:
            result["metadata"] = {}
        result["metadata"]["api_processing_time"] = round(processing_time, 3)
        result["metadata"]["timestamp"] = time.time()
        
        print(f"✅ Extraction completed in {processing_time:.2f}s")
        
        return result
        
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )


@app.post("/extract-batch")
async def extract_batch(
    files: list[UploadFile] = File(...),
    user_id: str = Form("batch_user")
):
    """
    Extract personas from multiple files in batch.
    
    Args:
        files: List of uploaded files
        user_id: User identifier for data organization
    
    Returns:
        List of extraction results
    """
    if len(files) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 files allowed per batch"
        )
    
    print(f"\n📦 Processing batch extraction: {len(files)} files for user: {user_id}")
    
    results = []
    
    for i, file in enumerate(files):
        try:
            print(f"📄 Processing file {i+1}/{len(files)}: {file.filename}")
            
            # Save file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                tmp_file_path = tmp_file.name
            
            try:
                # Extract from file
                result = await extractor.extract_from_file(tmp_file_path, f"{user_id}_file_{i}")
                result["file_info"] = {
                    "filename": file.filename,
                    "size": file.size,
                    "index": i
                }
                results.append(result)
            finally:
                # Clean up temporary file
                Path(tmp_file_path).unlink(missing_ok=True)
                
        except Exception as e:
            print(f"❌ Failed to process {file.filename}: {e}")
            results.append({
                "success": False,
                "error": str(e),
                "file_info": {
                    "filename": file.filename,
                    "size": file.size,
                    "index": i
                }
            })
    
    successful = sum(1 for r in results if r.get("success", False))
    print(f"✅ Batch completed: {successful}/{len(files)} successful")
    
    return {
        "batch_results": results,
        "summary": {
            "total_files": len(files),
            "successful": successful,
            "failed": len(files) - successful
        }
    }


@app.get("/user/{user_id}/files")
async def list_user_files(user_id: str):
    """List all files for a specific user."""
    try:
        files = await extractor.discover_user_files(user_id)
        return {
            "user_id": user_id,
            "files": files,
            "count": len(files)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list user files: {str(e)}"
        )


@app.delete("/user/{user_id}")
async def delete_user_data(user_id: str):
    """Delete all data for a specific user."""
    try:
        user_path = extractor.file_organizer.get_user_data_path(user_id)
        if user_path.exists():
            import shutil
            shutil.rmtree(user_path)
            return {"message": f"All data for user {user_id} has been deleted"}
        else:
            return {"message": f"No data found for user {user_id}"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete user data: {str(e)}"
        )


def run_server():
    """Run the API server."""
    print("🚀 Starting Persona Extraction API...")
    uvicorn.run(
        "persona_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    run_server()