# MultiAgent System Research Pipeline

A LangChain-powered multi-agent pipeline that automates the process of researching, scraping, synthesizing, and critically reviewing information on any given topic.

## Overview

This project uses an orchestrator pattern with several specialized agents and chains:

1. **Search Agent:** Uses the Tavily API to find relevant, recent URLs and snippets on the requested topic.
2. **Reader Agent:** Uses BeautifulSoup to perform deep-content scraping on the top URLs returned by the search agent, handling blocks and formatting.
3. **Writer Chain:** A prompt-engineered LLM chain that synthesizes the raw, scraped data into a structured executive markdown report with strict citations.
4. **Critic Chain:** A harsh, detail-oriented peer reviewer that grades the report against criteria like factual accuracy, depth, and citation integrity.
5. **Refinement Loop:** If the Critic flags the report as `NEEDS REVISION`, a targeted search is dynamically launched to gather any missing nuances, and the report is subsequently rewritten.

## Prerequisites

- Python 3.10+
- An API Key for Tavily (`TAVILY_API_KEY`)
- An API Key for your configured LLM provider (e.g., Mistral or Google GenAI).

## Setup

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   # On Mac/Linux:
   source .venv/bin/activate  
   # On Windows:
   .venv\Scripts\activate
   
   pip install -r requirement.txt
   ```

2. Create a `.env` file in the root directory and add your API keys:
   ```env
   TAVILY_API_KEY="your_tavily_key"
   MISTRAL_API_KEY="your_mistral_key"
   # GOOGLE_API_KEY="your_google_key" (if using Gemini)
   ```

## Usage

Simply run the main script and follow the interactive prompt:

```bash
python main.py
```

Provide a detailed research topic when asked (e.g., *"The impact of the 2026 EU AI Act on open-source developers"*). The pipeline will run autonomously through all 5 steps and eventually output the final, peer-reviewed markdown report directly to the console.
