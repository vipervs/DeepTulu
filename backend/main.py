"""
DR-Tulu Research Agent Backend Server

FastAPI server providing the research API endpoints.
Integrates with the official DR-Tulu MCP server for tool backends.
"""
import os
import asyncio
import json
import logging
from typing import Optional, List
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from agent.core import ResearchAgent
from mcp_server import start_mcp_server, wait_for_mcp_server_async, stop_mcp_server

# Load environment variables
load_dotenv()

LOG_LEVEL = os.getenv("BACKEND_LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL, format="[%(asctime)s] %(levelname)s %(name)s: %(message)s")

# Configuration
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Model configuration - supports Ollama, MLX, or any OpenAI-compatible endpoint
def _get_env(*names: str, default: Optional[str] = None) -> Optional[str]:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


MODEL_NAME = _get_env(
    "LLM_MODEL_NAME",
    "OLLAMA_MODEL",
    default="hf.co/mradermacher/DR-Tulu-8B-GGUF:Q4_K_M",
)
MODEL_BASE_URL = _get_env(
    "LLM_BASE_URL",
    "OLLAMA_BASE_URL",
    default="http://localhost:11434",
)
MODEL_API_KEY = _get_env("LLM_API_KEY", "OLLAMA_API_KEY", default="")

# MCP Server configuration
MCP_PORT = int(os.getenv("MCP_PORT", 8001))
MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")

# Global instances
agent: Optional[ResearchAgent] = None
mcp_process = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    global agent, mcp_process
    
    # Startup: Start MCP server first
    print(f"🚀 Starting MCP server on {MCP_HOST}:{MCP_PORT}")
    mcp_process = start_mcp_server(port=MCP_PORT, host=MCP_HOST)
    
    # Wait for MCP server to be ready
    mcp_ready = await wait_for_mcp_server_async(host=MCP_HOST, port=MCP_PORT, timeout=30)
    if not mcp_ready:
        print("⚠️ MCP server may not be ready, continuing anyway...")
    
    # Initialize agent with MCP connection
    print(f"Initializing ResearchAgent with model: {MODEL_NAME}")
    agent = ResearchAgent(
        model_name=MODEL_NAME,
        base_url=MODEL_BASE_URL,
        api_key=MODEL_API_KEY,
        mcp_port=MCP_PORT,
        mcp_host=MCP_HOST
    )
    
    yield
    
    # Shutdown
    print("Shutting down...")
    if agent:
        await agent.stop()
    
    if mcp_process:
        stop_mcp_server(mcp_process)
    
    print("ResearchAgent and MCP server shutdown complete")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="DeepTulu Research Agent",
    description="API for the DR-Tulu deep research agent with MCP tool backends",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResearchRequest(BaseModel):
    query: str
    instruction_type: str = "short_form"  # exact_answer, short_form, long_form
    files: List[str] = []


class HealthResponse(BaseModel):
    status: str
    model: str
    endpoint: str
    mcp_port: int


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check server and agent health."""
    return HealthResponse(
        status="healthy" if agent else "initializing",
        model=MODEL_NAME,
        endpoint=MODEL_BASE_URL,
        mcp_port=MCP_PORT
    )


@app.post("/research")
async def research(request: ResearchRequest):
    """
    Execute a research query and stream results.
    Returns Server-Sent Events (SSE) for real-time updates.
    """
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    # Resolve file paths
    file_paths = []
    for filename in request.files:
        file_path = UPLOAD_DIR / filename
        if file_path.exists():
            file_paths.append(str(file_path))
    
    async def event_generator():
        try:
            async for event in agent.run_research(
                query=request.query,
                instruction_type=request.instruction_type,
                files=file_paths if file_paths else None
            ):
                yield f"data: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            yield f"data: {json.dumps({'type': 'status', 'message': 'Research cancelled'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.post("/stop")
async def stop_research():
    """Stop the current research task immediately."""
    if agent:
        # Call the async stop method
        await agent.stop()
        return {"status": "stopped", "message": "Research stopped"}
    return {"status": "no_agent"}


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file (PDF) for research context."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Validate file type
    allowed_extensions = {".pdf", ".txt", ".md"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type {ext} not allowed. Allowed: {allowed_extensions}"
        )
    
    # Save file
    file_path = UPLOAD_DIR / file.filename
    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        return {
            "filename": file.filename,
            "size": len(content),
            "path": str(file_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")


@app.get("/files")
async def list_files():
    """List uploaded files."""
    files = []
    for f in UPLOAD_DIR.iterdir():
        if f.is_file():
            files.append({
                "name": f.name,
                "size": f.stat().st_size
            })
    return {"files": files}


@app.delete("/files/{filename}")
async def delete_file(filename: str):
    """Delete an uploaded file."""
    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    file_path.unlink()
    return {"status": "deleted", "filename": filename}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
