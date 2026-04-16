# 🔬 MultiAgent Research Pipeline

A LangChain-powered multi-agent pipeline that automates the process of researching, scraping, synthesizing, and critically reviewing information on any given topic — with both a **terminal CLI** and a **Streamlit web UI**.

---

## Architecture

```mermaid
flowchart LR
    A["🔍 Search Agent\n(Tavily API)"] --> B["📖 Reader Agent\n(BeautifulSoup)"]
    B --> C["✍️ Writer Chain\n(LLM)"]
    C --> D["🧐 Critic Chain\n(LLM)"]
    D -->|APPROVED| F["💾 Save Report"]
    D -->|NEEDS REVISION| E["🔄 Targeted Search\n+ Rewrite"]
    E --> D
```

| Step | Agent / Chain | Role |
|:----:|---------------|------|
| 1 | **Search Agent** | Uses the Tavily API to find relevant, recent URLs and snippets on the requested topic. |
| 2 | **Reader Agent** | Uses BeautifulSoup to deep-scrape the top 3 URLs returned by the search agent, handling blocks and formatting. |
| 3 | **Writer Chain** | A prompt-engineered LLM chain that synthesizes the raw, scraped data into a structured executive markdown report with strict citations. |
| 4 | **Critic Chain** | A harsh, detail-oriented peer reviewer that grades the report against criteria like factual accuracy, depth, and citation integrity. |
| 5 | **Refinement Loop** | If the Critic flags the report as `NEEDS REVISION`, a targeted search is launched to gather missing nuances. The report is rewritten and re-evaluated (loops up to 3 times, with visual score progression tracking). |

---

## Prerequisites

- Python 3.10+
- An API Key for [Tavily](https://app.tavily.com) (`TAVILY_API_KEY`)
- An API Key for your configured LLM provider (e.g., [Mistral](https://console.mistral.ai) or [Google GenAI](https://aistudio.google.com))

---

## Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/MultiAgent-System.git
   cd MultiAgent-System
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv .venv

   # On Mac/Linux:
   source .venv/bin/activate
   # On Windows:
   .venv\Scripts\activate

   pip install -r requirement.txt
   ```

3. **Create a `.env` file** in the root directory and add your API keys:
   ```env
   TAVILY_API_KEY="your_tavily_key"
   MISTRAL_API_KEY="your_mistral_key"
   # GOOGLE_API_KEY="your_google_key"  (if using Gemini)
   ```

---

## Usage

### 🖥️ Terminal Mode

Run the main script and follow the interactive prompt:

```bash
python main.py
```

Provide a detailed research topic when asked. The pipeline will run autonomously through all 5 steps and save the final report to the `reports/` folder.

### 🌐 Streamlit Web UI

Launch the web interface for a more visual experience:

```bash
streamlit run app.py
```

The Streamlit UI provides:
- Live progress tracking for each pipeline step
- Expandable intermediate results (search results, scraped content, critic feedback)
- Final report rendered as formatted Markdown
- Download button to export the report as `.md`

> **Note:** Both entry points share the same agents and chains (`Agents.py`, `tools.py`) but have completely separate orchestration logic. Neither depends on the other.

---

## Configuration

### Switching LLM Models

Edit the `llm` variable in `Agents.py`:

```python
# Mistral (default)
llm = init_chat_model(model="mistral-small", model_provider="mistralai", temperature=0)

# Google Gemini
llm = init_chat_model(model="gemini-2.0-flash", model_provider="google_genai", temperature=0)
```

Make sure the corresponding API key is set in your `.env` file.

### Adjusting Search Depth

In `tools.py`, modify the `web_search` tool:

```python
result = tavily.search(
    query=query,
    search_depth="advanced",  # Options: "basic" (fast) or "advanced" (detailed)
    max_results=5              # Increase for broader research
)
```

### Adjusting Scrape Length

In `tools.py`, modify the character limit per source:

```python
safe_text = clean_text(raw_text[:2500])  # Increase for deeper content per source
```

---

## Project Structure

```
MultiAgent-System/
├── Agents.py          # Agent & chain definitions (Search, Reader, Writer, Critic)
├── tools.py           # LangChain tools (web_search, scrape_multiple_urls)
├── pipeline.py        # Terminal pipeline orchestration
├── main.py            # Terminal entry point (CLI)
├── app.py             # Streamlit web UI entry point
├── requirement.txt    # Python dependencies
├── .env               # API keys (not committed to git)
├── .gitignore
├── pyproject.toml
└── reports/           # Generated reports (gitignored)
```

---

## Sample Output

<details>
<summary>📄 Click to expand — Example report on "SpaceX vs Blue Origin Launch Costs"</summary>

### Executive Summary

As of April 2026, **Blue Origin's New Glenn** is the only vehicle with a credible, near-term cost estimate of **$1,500/kg to LEO**, based on NASA and industry projections. In contrast, **SpaceX's Starship** remains in a theoretical cost-reduction phase, with no official 2026 pricing and only speculative targets as low as **$10/kg to LEO**.

### Comparative Cost per kg (LEO)

| Vehicle | LEO Capacity (kg) | Projected Cost per kg | Reliability Status |
|---------|-------------------:|----------------------:|-------------------|
| Falcon 9 | 22,800 | $2,720–$7,000 | Proven (100+ flights) |
| Starship | 100,000–150,000 (reusable) | $100–$1,000 (theoretical) | Unproven (6 test flights) |
| New Glenn | 45,000 | $1,500 | Early operational (2 flights) |

### Conclusion

Market demand for cost-effective launches will favor New Glenn in the near term, while Starship's long-term potential hinges on achieving high flight rates and refurbishment efficiency.

*Full report saved to `reports/comparison_of_launch_costs_per_kg_spacex_report.md`*

</details>

---

## Known Limitations

| Limitation | Details |
|-----------|---------|
| **No PDF support** | The scraper skips PDF URLs. Many authoritative research sources are PDFs. |
| **Character truncation** | Scraped content is truncated at 2,500 chars per source; search results at 3,000 chars. Long-form content loses information. |
| **Hardcoded refinement limit** | The refinement loop tries up to 3 times before gracefully exiting to protect the LLM context window. This cap is not yet configurable in the UI settings. |
| **No caching** | Repeated runs on similar topics re-hit the Tavily API and re-scrape URLs, consuming API credits. |
| **Hardcoded LLM** | The model is hardcoded in `Agents.py`. There is no automatic fallback if the API is down. |
| **No rate limiting on scraping** | Rapid HTTP requests may trigger anti-bot protections on some websites. |

---

## Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create a feature branch:** `git checkout -b feat/your-feature`
3. **Make your changes** and test locally
4. **Commit** with a clear message: `git commit -m "feat: add PDF scraping support"`
5. **Push** to your fork: `git push origin feat/your-feature`
6. **Open a Pull Request** against `main`

### Ideas for Contributions

- 📄 Add PDF scraping support (using `PyMuPDF` or `pdfplumber`)
- ⚡ Add async/parallel scraping for faster execution
- 🎛️ Add UI controls for max revisions directly in Streamlit settings
- 💾 Add a caching layer to avoid redundant API calls
- 🧪 Add unit tests for tools and pipeline
- 🌐 Add multi-language report support

---

## License

This project is open source and available under the [MIT License](LICENSE).
