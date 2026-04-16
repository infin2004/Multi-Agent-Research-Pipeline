from dotenv import load_dotenv
load_dotenv()
from langchain.tools import tool
import os,requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
from rich import print
from typing import List, Dict
import string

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


import string
import requests
from bs4 import BeautifulSoup
from langchain.tools import tool
from typing import List

def clean_text(text: str) -> str:
    """
    Removes non-printable characters (binary junk) that often 
    cause API connections to drop or disconnect.
    """
    # Keep only standard printable characters
    printable = set(string.printable)
    cleaned = ''.join(filter(lambda x: x in printable, text))
    
    # Remove excessive newlines to keep payload slim
    return " ".join(cleaned.split())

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
        # Skip PDFs for now as BeautifulSoup cannot parse binary PDF data
        if url.lower().endswith(".pdf"):
            combined_content.append(f"--- SOURCE: {url} ---\n[SKIPPED] This is a PDF. Use snippets instead.")
            continue

        try:
            response = requests.get(url, headers=headers, timeout=15)
            
            # Catch 403 blocks
            if response.status_code == 403:
                combined_content.append(f"--- SOURCE: {url} ---\nACCESS DENIED (403).")
                continue

            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Remove boilerplate
            for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
                element.decompose()

            content_area = soup.find('article') or soup.find('main') or soup
            paragraphs = content_area.find_all('p')
            
            # Extract and clean text
            raw_text = "\n".join([p.get_text().strip() for p in paragraphs if len(p.get_text()) > 20])
            
            # CRITICAL FIX: Clean the binary bytes before sending to LLM
            safe_text = clean_text(raw_text[:2500])
            
            combined_content.append(f"--- SOURCE: {url} ---\n{safe_text}")
            
        except Exception as e:
            combined_content.append(f"--- SOURCE: {url} ---\nERROR: Could not scrape ({str(e)})")

    # Combine and return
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