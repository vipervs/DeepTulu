"""
DR-Tulu Research Agent

Integrates with the official DR-Tulu agent library using:
- MCP Server for tool backends (Serper, Semantic Scholar, Jina, Crawl4AI)
- LLMToolClient for LLM interaction with automatic tool calling
- Official prompts and tool parsers

Uses Ollama as the LLM backend via litellm.
"""
import os
import re
import json
import time
import asyncio
from typing import Optional, List, Dict, Any, AsyncGenerator

# Official DR-Tulu imports
from dr_agent.client import LLMToolClient, GenerationConfig
from dr_agent.tool_interface.mcp_tools import (
    SerperSearchTool,
    SemanticScholarSnippetSearchTool,
    Crawl4AIBrowseTool,
    JinaBrowseTool,
)
from dr_agent.tool_interface.data_types import ToolOutput, DocumentToolOutput

# Import prompts from our local module (which uses official prompts)
from agent.prompts import SYSTEM_PROMPT, ADDITIONAL_INSTRUCTIONS


class ResearchAgent:
    """
    DR-Tulu style research agent using official components.
    
    Features:
    - MCP-backed tools (Serper, Semantic Scholar, Crawl4AI, Jina)
    - Automatic tool calling loop via LLMToolClient
    - Streaming events for frontend integration
    - Stop functionality via is_running flag
    """
    
    def __init__(
        self,
        model_name: str,
        base_url: str = "http://localhost:11434/v1",
        api_key: str = "ollama",
        mcp_port: int = 8001,
        mcp_host: str = "127.0.0.1"
    ):
        """
        Initialize the research agent.
        
        Args:
            model_name: Ollama model name (e.g., "hf.co/mradermacher/DR-Tulu-8B-i1-GGUF:IQ4_XS")
            base_url: Ollama API base URL
            api_key: API key (default "ollama" for local)
            mcp_port: Port where MCP server is running
            mcp_host: Host where MCP server is running
        """
        self.model_name = model_name
        self.base_url = base_url
        self.api_key = api_key
        self.mcp_port = mcp_port
        self.mcp_host = mcp_host
        
        self.is_running = False
        self._current_task: Optional[asyncio.Task] = None
        
        # Configuration
        self.max_tool_calls = 25
        self.max_tokens = 32000
        self.temperature = 0.7
        
        # Initialize tools and client
        self._init_tools()
        self._init_client()
        
        print(f"✓ Initialized ResearchAgent with model: {model_name}")
        print(f"  Ollama endpoint: {base_url}")
        print(f"  MCP server: {mcp_host}:{mcp_port}")
    
    def _init_tools(self):
        """Initialize MCP-backed tools."""
        # Use v20250824 parser for DR-Tulu's <call_tool>...</call_tool> format
        # This ensures proper stop sequences and tool call parsing
        tool_parser = "v20250824"
        
        # Google Search via Serper
        self.google_search_tool = SerperSearchTool(
            tool_parser=tool_parser,
            name="google_search",
            number_documents_to_search=10,
            timeout=60,
            transport_type="StreamableHttpTransport",
            mcp_port=self.mcp_port,
            mcp_host=self.mcp_host,
        )
        
        # Snippet Search (Semantic Scholar)
        self.snippet_search_tool = SemanticScholarSnippetSearchTool(
            tool_parser=tool_parser,
            name="snippet_search",
            number_documents_to_search=10,
            timeout=60,
            transport_type="StreamableHttpTransport",
            mcp_port=self.mcp_port,
            mcp_host=self.mcp_host,
        )
        
        # Browse Webpage via Crawl4AI
        self.browse_tool = Crawl4AIBrowseTool(
            tool_parser=tool_parser,
            name="browse_webpage",
            max_pages_to_fetch=5,
            timeout=120,
            context_chars=6000,
            transport_type="StreamableHttpTransport",
            mcp_port=self.mcp_port,
            mcp_host=self.mcp_host,
        )
        
        self.tools = [
            self.google_search_tool,
            self.snippet_search_tool,
            self.browse_tool,
        ]
        
        print(f"  Tools initialized: {[t.name for t in self.tools]}")
    
    def _init_client(self):
        """Initialize the LLM client with tools."""
        # For litellm with Ollama:
        # - Use "ollama_chat/model-name" format for chat completions
        # - Do NOT set base_url - litellm automatically uses localhost:11434
        litellm_model = f"ollama_chat/{self.model_name}"
        
        # Generation config
        gen_config = GenerationConfig(
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        
        # Note: Don't pass base_url when using ollama_chat/ prefix
        # litellm handles the Ollama connection automatically
        self.client = LLMToolClient(
            model_name=litellm_model,
            api_key=self.api_key,
            tools=self.tools,
            generation_config=gen_config,
        )
    
    def _build_messages(self, query: str, instruction_type: str, files: List[str] = None) -> List[Dict[str, str]]:
        """Build the message list for the LLM."""
        # Get additional instructions based on type
        additional_instruction = ADDITIONAL_INSTRUCTIONS.get(instruction_type, "")
        
        user_content = query
        if additional_instruction:
            user_content = f"{query}\n\n{additional_instruction}"
        if files:
            user_content += "\n\nAvailable files for analysis:"
            for file_path in files:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        # Truncate if too long (e.g. 10k chars per file)
                        if len(content) > 10000:
                            content = content[:10000] + "... [truncated]"
                        user_content += f"\n\n--- File: {os.path.basename(file_path)} ---\n{content}\n--- End of File ---"
                except Exception as e:
                    user_content += f"\n\nCould not read file {os.path.basename(file_path)}: {e}"
        
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ]
    
    def _extract_answer(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """
        Extract answer and boxed value from generated text.
        
        This matches the official dr-tulu behavior:
        1. First try to extract content within <answer></answer> tags
        2. If no answer tags, try to extract content after </think> tags
        3. If neither, return None (don't send raw generated text)
        
        Based on dr-tulu's postprocess_output and _extract_answer_string methods.
        """
        answer = None
        boxed = None
        
        # Try to extract content within <answer></answer> tags
        if "<answer>" in text:
            # Extract content between tags (handles incomplete closing tag)
            match = re.search(r'<answer>(.*?)(?:</answer>|$)', text, re.DOTALL)
            if match:
                answer = match.group(1).strip()
        
        # If no answer tag found, try extracting content after </think> tags
        # This is a fallback for when the model generates reasoning but no formal answer
        elif "</think>" in text:
            # Get everything after the last </think> tag
            parts = text.split("</think>")
            if len(parts) > 1:
                answer = "".join(parts[1:]).strip()
                # Only use this if it's not empty and not just tool calls
                if not answer or answer.startswith("<call_tool"):
                    answer = None
        
        # Extract boxed value if answer was found
        if answer:
            # Handle LaTeX style \boxed{1{,}000}
            # Matches \boxed{...} allowing for one level of nested braces or non-brace characters
            boxed_match = re.search(r'\\boxed\{((?:[^{}]|\{[^{}]*\})+)\}', answer)
            if boxed_match:
                boxed = boxed_match.group(1)
        
        return answer, boxed
    
    async def stop(self):
        """Stop the current research task."""
        print("🛑 Stop signal received")
        self.is_running = False
        if self._current_task and not self._current_task.done():
            self._current_task.cancel()
            try:
                await self._current_task
            except asyncio.CancelledError:
                pass
        self._current_task = None
    
    async def run_research(
        self,
        query: str,
        instruction_type: str = "short_form",
        files: List[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Run the research loop and yield live events for the frontend."""
        self.is_running = True

        event_queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_running_loop()
        full_trace: List[Dict[str, Any]] = []
        phase_state = {"in_answer": False}
        current_stage: Optional[str] = None

        def enqueue(event: Dict[str, Any]):
            """Thread-safe queue insertion for streaming events."""
            if not event:
                return
            event.setdefault("timestamp", time.time())
            loop.call_soon_threadsafe(event_queue.put_nowait, event)

        def set_stage(stage: Optional[str], message: str):
            nonlocal current_stage
            if not stage or current_stage == stage:
                return
            current_stage = stage
            enqueue({"type": "stage", "stage": stage, "message": message})

        def build_result_preview(output: ToolOutput) -> str:
            if isinstance(output, DocumentToolOutput) and getattr(output, "documents", None):
                preview_payload = []
                for doc in output.documents[:5]:
                    preview_payload.append({"title": doc.title, "url": doc.url, "content": (doc.snippet or "")[:200]})
                return json.dumps(preview_payload)
            if output.output:
                return str(output.output)[:500]
            return ""

        def emit_rubric_events(generated_text: str, tool_calls: int):
            rubric_checks = [
                ("Answer uses citations", "<cite" in generated_text, "Answer references retrieved sources."),
                ("Answer enclosed in <answer> tags", "<answer>" in generated_text and "</answer>" in generated_text, "Response follows required format."),
                ("Searched with MCP tools", tool_calls > 0, "Agent leveraged MCP tools before finalizing."),
            ]
            for name, passed, detail in rubric_checks:
                enqueue({
                    "type": "rubric",
                    "name": name,
                    "status": "pass" if passed else "warn",
                    "detail": detail
                })

        def on_step_callback(text: str, tool_outputs: List[ToolOutput]):
            if not self.is_running:
                return

            if text:
                lower_text = text.lower()
                if "<answer>" in lower_text:
                    phase_state["in_answer"] = True
                if "</answer>" in lower_text:
                    phase_state["in_answer"] = False

                phase = "synthesis" if phase_state["in_answer"] else "reasoning"
                set_stage(
                    "synthesis" if phase_state["in_answer"] else "reasoning",
                    "Writing final report" if phase_state["in_answer"] else "Thinking through evidence"
                )

                enqueue({"type": "token", "content": text, "phase": phase})
                enqueue({"type": "log", "content": text})
                full_trace.append({"role": "assistant", "content": text})

            for output in tool_outputs:
                if not self.is_running:
                    return

                set_stage("search", f"Calling {output.tool_name}")

                enqueue({
                    "type": "tool_call",
                    "name": output.tool_name,
                    "query": getattr(output, 'query', ''),
                    "params": {},
                    "call_id": output.call_id
                })

                enqueue({
                    "type": "tool_result",
                    "name": output.tool_name,
                    "call_id": output.call_id,
                    "result_preview": build_result_preview(output)
                })

                full_trace.append({"role": "tool", "name": output.tool_name, "call_id": output.call_id})

        async def generation():
            try:
                set_stage("plan", "Reviewing instructions")
                enqueue({"type": "status", "message": "Starting research..."})

                messages = self._build_messages(query, instruction_type, files)
                enqueue({"type": "status", "message": "Thinking..."})

                # Determine max tool calls based on instruction type
                tool_limit_map = {
                    "exact_answer": 3,
                    "short_form": 10,
                    "long_form": 20
                }
                current_max_tool_calls = tool_limit_map.get(instruction_type, 10)
                
                result = await self.client.generate_with_tools(
                    messages,
                    max_tool_calls=current_max_tool_calls,
                    include_tool_results=True,
                    verbose=False,
                    on_step_callback=on_step_callback,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )

                if not self.is_running:
                    enqueue({"type": "status", "message": "Research stopped by user."})
                    return

                generated_text = result.generated_text
                enqueue({"type": "log", "content": generated_text})

                answer, boxed = self._extract_answer(generated_text)
                
                # Only send the extracted answer, never the raw generated_text
                # If no answer was extracted, provide a helpful error message
                if answer:
                    enqueue({"type": "answer", "content": answer, "boxed": boxed})
                else:
                    error_msg = ("The model did not produce a complete answer. "
                                "This may happen if the question is too complex or if the model "
                                "reached its token limit before generating an answer.")
                    enqueue({"type": "answer", "content": error_msg, "boxed": None})
                    enqueue({"type": "log", "content": f"⚠️ No answer extracted. Full output length: {len(generated_text)} chars"})
                emit_rubric_events(generated_text, result.tool_call_count)

                set_stage("complete", "Report ready")
                enqueue({"type": "status", "message": f"Research complete. ({result.tool_call_count} tool calls)"})
                enqueue({"type": "trace", "data": full_trace})
            except asyncio.CancelledError:
                enqueue({"type": "status", "message": "Research cancelled."})
                return
            except Exception as e:
                print(f"❌ Research error: {e}")
                import traceback
                traceback.print_exc()
                enqueue({"type": "error", "message": str(e)})
            finally:
                self.is_running = False
                enqueue({"type": "_done"})

        generation_task = asyncio.create_task(generation())
        self._current_task = generation_task

        try:
            while True:
                event = await event_queue.get()
                if event.get("type") == "_done":
                    break
                yield event
        finally:
            if not generation_task.done():
                generation_task.cancel()
                try:
                    await generation_task
                except asyncio.CancelledError:
                    pass
            else:
                await generation_task
            self._current_task = None

    async def run_full_task(self, user_query: str, files: List[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Legacy method - redirects to run_research."""
        async for event in self.run_research(user_query, instruction_type="short_form", files=files):
            yield event
