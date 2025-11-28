"""
Browse Webpage Tool for DR-Tulu
Fetches and extracts content from URLs using Jina Reader API or fallback methods.
"""
import os
import asyncio
import aiohttp
import requests
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()


class BrowseTool:
    """
    Tool for browsing and extracting content from webpages.
    Uses Jina Reader API as primary method with fallback options.
    """
    
    def __init__(self):
        self.jina_api_key = os.getenv("JINA_API_KEY")
        self.timeout = 30
        
        if self.jina_api_key:
            print("✓ BrowseTool initialized with Jina Reader API")
        else:
            print("⚠ BrowseTool: No JINA_API_KEY found, using fallback extraction")
    
    async def fetch(self, url: str) -> dict:
        """
        Fetch and extract content from a URL.
        
        Args:
            url: The URL to fetch
            
        Returns:
            Dict with keys: title, url, content, error (if any)
        """
        # Try Jina Reader API first
        if self.jina_api_key:
            result = await self._fetch_with_jina(url)
            if not result.get("error"):
                return result
        
        # Fallback to simple extraction
        return await self._fetch_with_fallback(url)
    
    async def _fetch_with_jina(self, url: str) -> dict:
        """
        Fetch content using Jina Reader API.
        https://jina.ai/reader/
        """
        try:
            jina_url = f"https://r.jina.ai/{url}"
            headers = {
                "Authorization": f"Bearer {self.jina_api_key}",
                "Accept": "application/json",
                "X-Return-Format": "markdown"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(jina_url, headers=headers, timeout=aiohttp.ClientTimeout(total=self.timeout)) as response:
                    if response.status == 200:
                        # Jina returns JSON with title, content, etc.
                        try:
                            data = await response.json()
                            return {
                                "title": data.get("title", ""),
                                "url": url,
                                "content": data.get("content", data.get("text", "")),
                                "error": None
                            }
                        except:
                            # If not JSON, treat as text
                            text = await response.text()
                            return {
                                "title": "",
                                "url": url,
                                "content": text,
                                "error": None
                            }
                    else:
                        return {
                            "title": "",
                            "url": url,
                            "content": "",
                            "error": f"Jina API returned status {response.status}"
                        }
        except asyncio.TimeoutError:
            return {
                "title": "",
                "url": url,
                "content": "",
                "error": "Request timed out"
            }
        except Exception as e:
            return {
                "title": "",
                "url": url,
                "content": "",
                "error": str(e)
            }
    
    async def _fetch_with_fallback(self, url: str) -> dict:
        """
        Fallback method using requests and BeautifulSoup.
        """
        try:
            from bs4 import BeautifulSoup
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # Use asyncio.to_thread for sync requests
            response = await asyncio.to_thread(
                lambda: requests.get(url, headers=headers, timeout=self.timeout)
            )
            
            if response.status_code != 200:
                return {
                    "title": "",
                    "url": url,
                    "content": "",
                    "error": f"HTTP {response.status_code}"
                }
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract title
            title = ""
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)
            
            # Remove script and style elements
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                element.decompose()
            
            # Try to find main content
            main_content = None
            for selector in ['article', 'main', '[role="main"]', '.content', '.post', '#content']:
                main_content = soup.select_one(selector)
                if main_content:
                    break
            
            if main_content:
                text = main_content.get_text(separator='\n', strip=True)
            else:
                # Fall back to body
                body = soup.find('body')
                text = body.get_text(separator='\n', strip=True) if body else soup.get_text(separator='\n', strip=True)
            
            # Clean up the text
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            content = '\n'.join(lines)
            
            return {
                "title": title,
                "url": url,
                "content": content[:15000],  # Limit content size
                "error": None
            }
            
        except ImportError:
            return {
                "title": "",
                "url": url,
                "content": "",
                "error": "BeautifulSoup not available for fallback extraction"
            }
        except Exception as e:
            return {
                "title": "",
                "url": url,
                "content": "",
                "error": str(e)
            }
    
    def fetch_sync(self, url: str) -> dict:
        """
        Synchronous version of fetch for non-async contexts.
        """
        return asyncio.run(self.fetch(url))



