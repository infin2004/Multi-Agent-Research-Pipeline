from dotenv import load_dotenv
load_dotenv()
from langchain.tools import tool
import os,requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
from rich import print
from typing import List, Dict

@tool
def web_search(query: str, search_depth: str = "advanced") -> List[Dict]:
    """
    Finds high-quality sources and URLs for research on a topic.
    Returns a list of dictionaries containing title, url, and a snippet.
    Use 'advanced' depth for technical/deep research and 'basic' for quick facts.
    """
    tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    
    # We remove time_range="day" for general research 
    # but use search_depth="advanced" for better quality.
    result = tavily.search(
        query=query,
        search_depth=search_depth,
        max_results=5
    )
    
    # Return structured data instead of a single string
    # This allows the next agent (Scraper) to loop through URLs easily
    return [
        {
            "title": r['title'],
            "url": r['url'],
            "snippet": r.get('content', '')[:400]
        }
        for r in result.get('results',[])
    ]


@tool
def scrape_multiple_urls(urls: List[str]) -> str:
    """
    Scrapes full text content from a LIST of URL strings.
    Returns a combined string of all research data.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
    }
    
    combined_content = []

    for url in urls:
        try:
            response = requests.get(url, headers=headers, timeout=15)
           # FIX 1: Catch 403 blocks before they crash the agent
            if response.status_code == 403:
                return f"ACCESS DENIED (403): {url} blocks scrapers. Agent, find a different source."

            response.raise_for_status()
            
            # FIX 2: Solve the encoding error (bytes 0x81...)
            response.encoding = response.apparent_encoding
            
            # If the text is empty or garbled, use UnicodeDammit (built into BS4)
            soup = BeautifulSoup(response.text, 'lxml')
            
            for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
                element.decompose()

            content_area = soup.find('article') or soup.find('main') or soup
            paragraphs = content_area.find_all('p')
            article_text = "\n".join([p.get_text().strip() for p in paragraphs if len(p.get_text()) > 20])
            
            # Keep only the first 2500 characters per source to save tokens
            combined_content.append(f"--- SOURCE: {url} ---\n{article_text[:2500]}")
            
        except Exception as e:
            combined_content.append(f"--- SOURCE: {url} ---\nERROR: Could not scrape ({str(e)})")

    return "\n\n".join(combined_content)


# test_data = [
#     {
#         'title': 'US-Israel war with Iran | Latest News and Updates | BBC News',
#         'url': 'https://www.bbc.com/news/topics/cx2jyv8j8gwt',
#         'snippet': """JD Vance and David Lammy shaking hands in an office, in front of two flags.
#                       Their relations remain warm just as those between their leaders seems 
#                       decidedly chilly, Chris Mason writes."""
#     }
# ]

# # This is the correct way to trigger a single-argument LangChain tool
# try:
#     print(scrape_article_content.invoke({"search_results": test_data}))
# except Exception as e:
#     print(f"Error during execution: {e}")