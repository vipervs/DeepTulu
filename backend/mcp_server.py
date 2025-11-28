"""
MCP Server Launcher for DR-Tulu Research Agent

This module provides functionality to start and manage the DR-Tulu MCP server
which provides tool backends (Serper, Semantic Scholar, Jina, Crawl4AI).
"""
import subprocess
import os
import sys
import time
import signal
import asyncio
from pathlib import Path


# Default MCP server configuration
MCP_PORT = int(os.getenv("MCP_PORT", 8001))
MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")


def start_mcp_server(port: int = None, host: str = None) -> subprocess.Popen:
    """
    Start the DR-Tulu MCP server as a subprocess.
    
    Args:
        port: Port to run the MCP server on (default: MCP_PORT env var or 8001)
        host: Host to bind to (default: MCP_HOST env var or 127.0.0.1)
    
    Returns:
        subprocess.Popen: The MCP server process
    """
    port = port or MCP_PORT
    host = host or MCP_HOST
    
    cmd = [
        sys.executable,  # Use the same Python interpreter
        "-m", "dr_agent.mcp_backend.main",
        "--transport", "streamable-http",
        "--port", str(port),
        "--host", host,
        "--log-level", "info"
    ]
    
    # Pass through environment variables (API keys, etc.)
    env = os.environ.copy()
    
    print(f"🚀 Starting MCP server on {host}:{port}")
    print(f"   Command: {' '.join(cmd)}")
    
    process = subprocess.Popen(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    return process


def wait_for_mcp_server(host: str = None, port: int = None, timeout: int = 30) -> bool:
    """
    Wait for the MCP server to be ready by checking its health endpoint.
    
    Args:
        host: MCP server host
        port: MCP server port
        timeout: Maximum time to wait in seconds
    
    Returns:
        bool: True if server is ready, False if timeout
    """
    import aiohttp
    import asyncio
    
    host = host or MCP_HOST
    port = port or MCP_PORT
    url = f"http://{host}:{port}/health"
    
    async def check_health():
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                        if response.status == 200:
                            print(f"✓ MCP server is ready at {host}:{port}")
                            return True
            except Exception:
                pass
            await asyncio.sleep(0.5)
        return False
    
    return asyncio.get_event_loop().run_until_complete(check_health())


async def wait_for_mcp_server_async(host: str = None, port: int = None, timeout: int = 30) -> bool:
    """
    Async version: Wait for the MCP server to be ready.
    """
    import aiohttp
    
    host = host or MCP_HOST
    port = port or MCP_PORT
    url = f"http://{host}:{port}/health"
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                    if response.status == 200:
                        print(f"✓ MCP server is ready at {host}:{port}")
                        return True
        except Exception:
            pass
        await asyncio.sleep(0.5)
    
    print(f"⚠️ MCP server did not become ready within {timeout}s")
    return False


def stop_mcp_server(process: subprocess.Popen, timeout: int = 5):
    """
    Stop the MCP server gracefully.
    
    Args:
        process: The MCP server process
        timeout: Time to wait for graceful shutdown before killing
    """
    if process is None:
        return
    
    print("🛑 Stopping MCP server...")
    
    # Try graceful termination first
    process.terminate()
    
    try:
        process.wait(timeout=timeout)
        print("✓ MCP server stopped gracefully")
    except subprocess.TimeoutExpired:
        print("⚠️ MCP server did not stop gracefully, killing...")
        process.kill()
        process.wait()
        print("✓ MCP server killed")


# For running standalone
if __name__ == "__main__":
    import asyncio
    
    process = start_mcp_server()
    
    try:
        # Wait for server to be ready
        asyncio.run(wait_for_mcp_server_async())
        
        # Keep running until interrupted
        print("MCP server running. Press Ctrl+C to stop.")
        process.wait()
    except KeyboardInterrupt:
        stop_mcp_server(process)

