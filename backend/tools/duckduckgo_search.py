import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus

class DuckDuckGoSearchTool:
    """Simple DuckDuckGo search without API key"""
    
    def search(self, query: str, max_results=5):
        """
        Searches DuckDuckGo and returns results.
        Returns a list of results with title, url, and content.
        """
        try:
            # DuckDuckGo HTML search
            url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            
            # Parse search results
            for result_div in soup.find_all('div', class_='result')[:max_results]:
                try:
                    title_elem = result_div.find('a', class_='result__a')
                    snippet_elem = result_div.find('a', class_='result__snippet')
                    
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                        url = title_elem.get('href', '')
                        content = snippet_elem.get_text(strip=True) if snippet_elem else ''
                        
                        results.append({
                            'title': title,
                            'url': url,
                            'content': content
                        })
                except Exception as e:
                    continue
            
            if not results:
                return [{"title": "No Results", "content": f"No search results found for: {query}", "url": ""}]
            
            return results
            
        except Exception as e:
            return [{"title": "Error", "content": f"Search failed: {str(e)}", "url": ""}]
