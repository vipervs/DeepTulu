"""
Snippet Search Tool for DR-Tulu
Searches academic papers using Semantic Scholar API.
"""
import os
import asyncio
import aiohttp
from dotenv import load_dotenv

load_dotenv()


class SnippetSearchTool:
    """
    Tool for searching academic paper snippets using Semantic Scholar API.
    Provides focused snippet retrieval from scientific papers.
    """
    
    def __init__(self):
        self.api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
        self.base_url = "https://api.semanticscholar.org/graph/v1"
        self.timeout = 30
        
        if self.api_key:
            print("✓ SnippetSearchTool initialized with Semantic Scholar API")
        else:
            print("⚠ SnippetSearchTool: No API key, using free tier (rate limited)")
    
    async def search(self, query: str, limit: int = 10, year: str = None, fields_of_study: str = None) -> list:
        """
        Search for academic papers matching the query.
        
        Args:
            query: Search query string
            limit: Maximum number of results (default 10)
            year: Publication year filter (e.g., "2024" or "2020-2025")
            fields_of_study: Comma-separated list of fields to filter
            
        Returns:
            List of paper results with title, snippet, url, etc.
        """
        try:
            # Build search URL
            url = f"{self.base_url}/paper/search"
            
            params = {
                "query": query,
                "limit": min(limit, 100),  # API max is 100
                "fields": "title,abstract,url,year,authors,citationCount,venue"
            }
            
            # Add year filter if provided
            if year:
                if "-" in str(year):
                    # Range format: "2020-2025"
                    start, end = year.split("-")
                    params["year"] = f"{start.strip()}-{end.strip()}"
                else:
                    params["year"] = str(year)
            
            # Add fields of study filter if provided
            if fields_of_study:
                # Clean up and format fields
                fields = [f.strip() for f in fields_of_study.split(",")]
                params["fieldsOfStudy"] = ",".join(fields)
            
            headers = {}
            if self.api_key:
                headers["x-api-key"] = self.api_key
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers, 
                                       timeout=aiohttp.ClientTimeout(total=self.timeout)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._format_results(data.get("data", []))
                    elif response.status == 429:
                        return [{"title": "Rate Limited", "content": "Semantic Scholar API rate limit reached. Please try again later.", "url": ""}]
                    else:
                        error_text = await response.text()
                        return [{"title": "Error", "content": f"API error {response.status}: {error_text[:200]}", "url": ""}]
                        
        except asyncio.TimeoutError:
            return [{"title": "Timeout", "content": "Search request timed out", "url": ""}]
        except Exception as e:
            return [{"title": "Error", "content": f"Search failed: {str(e)}", "url": ""}]
    
    def _format_results(self, papers: list) -> list:
        """Format Semantic Scholar results to match expected output format."""
        results = []
        
        for paper in papers:
            if not paper:
                continue
                
            # Get paper URL - use S2 URL if no external URL
            paper_id = paper.get("paperId", "")
            url = paper.get("url", f"https://www.semanticscholar.org/paper/{paper_id}")
            
            # Format authors
            authors = paper.get("authors", [])
            author_str = ", ".join([a.get("name", "") for a in authors[:3]])
            if len(authors) > 3:
                author_str += " et al."
            
            # Build snippet from abstract
            abstract = paper.get("abstract", "") or ""
            year = paper.get("year", "")
            venue = paper.get("venue", "")
            citations = paper.get("citationCount", 0)
            
            # Create content snippet
            content_parts = []
            if author_str:
                content_parts.append(f"Authors: {author_str}")
            if year:
                content_parts.append(f"Year: {year}")
            if venue:
                content_parts.append(f"Venue: {venue}")
            if citations:
                content_parts.append(f"Citations: {citations}")
            if abstract:
                content_parts.append(f"\n{abstract[:500]}")
            
            results.append({
                "title": paper.get("title", "Untitled"),
                "url": url,
                "content": "\n".join(content_parts),
                "snippet": abstract[:300] if abstract else "",
                "year": year,
                "citations": citations
            })
        
        return results
    
    def search_sync(self, query: str, limit: int = 10, year: str = None, fields_of_study: str = None) -> list:
        """Synchronous version for non-async contexts."""
        return asyncio.run(self.search(query, limit, year, fields_of_study))



