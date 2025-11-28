import os
import requests
from dotenv import load_dotenv
from tools.duckduckgo_search import DuckDuckGoSearchTool

load_dotenv()


class SearchTool:
    """
    Web search tool using Serper API (Google) with DuckDuckGo fallback.
    """
    
    def __init__(self):
        self.serper_api_key = os.getenv("SERPER_API_KEY")
        if not self.serper_api_key:
            print("⚠️  SERPER_API_KEY not found, will use DuckDuckGo fallback")
        
        # Initialize DuckDuckGo fallback
        self.fallback = DuckDuckGoSearchTool()

    def search(self, query: str, max_results=5, gl="us", hl="en"):
        """
        Executes a search query using Serper API (Google) with DuckDuckGo fallback.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            gl: Geolocation for search (e.g., 'us', 'uk', 'de')
            hl: Host language (e.g., 'en', 'de', 'fr')
        
        Returns:
            List of results with title, url, and content/snippet.
        """
        # Try Serper API first
        if self.serper_api_key:
            try:
                results = self._search_with_serper(query, max_results, gl, hl)
                if results:
                    return results
            except Exception as e:
                print(f"⚠️  Serper search failed, using DuckDuckGo fallback: {e}")
        
        # Fallback to DuckDuckGo
        print(f"🔍 Using DuckDuckGo search for: {query}")
        return self.fallback.search(query, max_results)
    
    def _search_with_serper(self, query: str, max_results: int, gl: str, hl: str):
        """
        Search using Serper API (Google Search).
        """
        url = "https://google.serper.dev/search"
        headers = {
            "X-API-KEY": self.serper_api_key,
            "Content-Type": "application/json"
        }
        payload = {
            "q": query,
            "num": max_results,
            "gl": gl,
            "hl": hl
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        results = []
        
        # Process organic results
        for item in data.get("organic", [])[:max_results]:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("link", ""),
                "content": item.get("snippet", "")
            })
        
        # Include knowledge graph if available
        kg = data.get("knowledgeGraph")
        if kg and len(results) < max_results:
            kg_content = kg.get("description", "")
            if kg_content:
                results.insert(0, {
                    "title": kg.get("title", "Knowledge Graph"),
                    "url": kg.get("website", kg.get("descriptionLink", "")),
                    "content": kg_content
                })
        
        return results
