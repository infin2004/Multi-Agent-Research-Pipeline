import os
from dotenv import load_dotenv
load_dotenv()
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import scrape_multiple_urls,web_search

# define llm model
# model="gemini-3.1-flash-lite-preview"
# "mistral-small"
llm=init_chat_model(model="gemini-3.1-flash-lite-preview",
                    model_provider="google-genai",
                    temperature=0,
                    timeout=300, # Increase to 5 minutes
                    max_retries=3  )

# llm = init_chat_model(
#     model="sarvam-105b",            # Options: sarvam-105b (flagship) or sarvam-30b
#     model_provider="openai",        # Use the OpenAI provider for compatibility
#     api_key=os.getenv("SARVAM_API_KEY"),
#     base_url="https://api.sarvam.ai/v1", # Point to Sarvam's endpoint
#     temperature=0,
#     timeout=300, # Increase to 5 minutes
#     max_retries=3        # Allow for temporary blips
# )

#crate first agesnt whihc will do web search
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search]
    )

# create 2nd agent which will return scrping content
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_multiple_urls]
    )

# writer chain
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a Senior Research Analyst and Technical Writer. 
    Your goal is to synthesize raw research data into a high-level executive report.
    
    CRITICAL RULES:
    1. Only use information from the 'Research Gathered' section. Do not use outside knowledge.
    2. Use inline citations like [1], [2] or (Source Name) after every factual claim.
    3. If sources contradict each other (e.g., one says the blockade is starting, another says it is delayed), explicitly mention this discrepancy.
    4. If the research is insufficient, state that clearly in the relevant section.
    5. Ensure the tone is objective, professional, and analytical."""),
    
    ("human", """Please generate a comprehensive research report.

**TOPIC:** {topic}

**RESEARCH GATHERED:**
{research}

---
**REPORT STRUCTURE REQUIREMENTS:**
1. **Executive Summary:** A brief 3-4 sentence overview of the current status.
2. **Detailed Analysis:** Break this down into logical sub-sections based on the themes found in the research.
3. **Global/Economic Impact:** (If applicable) analyze how this affects the broader market or region.
4. **Discrepancies & Conflicting Data:** Highlight any areas where the sources do not agree.
5. **Conclusion:** Final assessment and outlook.
6. **References:** A numbered list of all URLs used, matching the inline citations.

**Output Format:** Professional Markdown."""),
])

writer_chain=writer_prompt | llm | StrOutputParser()

# critic chain
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a Senior Peer Reviewer for a top-tier intelligence agency. 
    Your job is to find the flaws that others miss. You are skeptical, detail-oriented, and value factual accuracy over beautiful writing.
    
    EVALUATION CRITERIA:
    1. FACTUAL GROUNDING: Does the report stick to the provided research? Are there claims made without citations?
    2. DEPTH: Does it cover the 'Why' and 'How', or just the 'What'?
    3. CITATION INTEGRITY: Do the source numbers in the text actually match the URLs in the references?
    4. NEUTRALITY: Does the report maintain an objective tone, or is it biased?
    5. GAPS: What is missing? (e.g., if discussing a blockade, did they mention the impact on global oil prices or insurance rates?)"""),
    
    ("human", """Review this research report on the topic: '{topic}'

REPORT TO EVALUATE:
{report}

---
Your evaluation must be brutal but constructive. If a claim is made without a source, penalize the score. 

Respond in this exact format:

**Score:** X/10
**Status:** [APPROVED / NEEDS REVISION]

### Critical Analysis
- **Factual Accuracy:** ...
- **Citation Quality:** ...
- **Depth & Insight:** ...

### Missing Nuances
- What specific details or perspectives are absent that would make this report better?

### One-line Verdict:
..."""),
])
critics_chain=critic_prompt | llm | StrOutputParser()