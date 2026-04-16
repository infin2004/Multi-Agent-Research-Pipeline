import os
import re
import streamlit as st
from Agents import build_search_agent, build_reader_agent, writer_chain, critics_chain
from pipeline import extract_score, extract_status

# ──────────────────────────────────────────────
# Page Config & Custom CSS
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Agent Research Pipeline",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* ── Global ── */
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #1a1a2e 50%, #16213e 100%);
    }

    /* ── Header ── */
    .hero-title {
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(90deg, #00d2ff, #7b2ff7, #ff6fd8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .hero-sub {
        color: #a0aec0;
        font-size: 1.05rem;
        margin-top: 0;
    }

    /* ── Card container ── */
    .result-card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
    }

    /* ── Step badges ── */
    .step-badge {
        display: inline-block;
        background: linear-gradient(135deg, #7b2ff7, #00d2ff);
        color: white;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.5px;
        margin-bottom: 8px;
    }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: rgba(15, 12, 41, 0.95);
        border-right: 1px solid rgba(255, 255, 255, 0.06);
    }

    /* ── Metric cards ── */
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 12px 16px;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────
def sanitize_filename(filename: str) -> str:
    """Removes invalid characters and replaces spaces with underscores."""
    filename = re.sub(r'[^\w\s-]', '', filename).strip().lower()
    return re.sub(r'[-\s]+', '_', filename)


# ──────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    st.divider()
    st.markdown("**Model:** `mistral-small`")
    st.markdown("**Search:** Tavily API (advanced)")
    st.markdown("**Sources scraped:** Top 3")
    st.divider()
    st.markdown(
        "##### 📖 How it works\n"
        "1. **Search** — finds relevant sources\n"
        "2. **Read** — scrapes top articles\n"
        "3. **Write** — drafts an executive report\n"
        "4. **Critique** — peer-reviews the draft\n"
        "5. **Refine** — rewrites if critic flags issues"
    )
    st.divider()
    st.caption("Built with LangChain + Streamlit")


# ──────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────
st.markdown('<p class="hero-title">🔬 Multi-Agent Research Pipeline</p>', unsafe_allow_html=True)
st.markdown('<p class="hero-sub">Enter any topic and let AI agents research, write, and peer-review a professional report for you.</p>', unsafe_allow_html=True)
st.markdown("")

# ──────────────────────────────────────────────
# Topic Input
# ──────────────────────────────────────────────
col_input, col_btn = st.columns([4, 1])
with col_input:
    topic = st.text_input(
        "Research Topic",
        placeholder="e.g. The impact of the 2026 EU AI Act on open-source developers",
        label_visibility="collapsed",
    )
with col_btn:
    run_btn = st.button("🚀 Start Research", type="primary", use_container_width=True)

st.markdown("")

# ──────────────────────────────────────────────
# Pipeline Execution
# ──────────────────────────────────────────────
if run_btn and topic.strip():

    state = {}
    state["score_history"] = []  # Track critic scores across all rounds

    # ── STEP 1: Search Agent ──
    with st.status("🔍 **Step 1** — Search Agent is finding sources...", expanded=True) as status:
        search_agent = build_search_agent()
        search_result = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}. Ensure you provide the full URLs in your response.")]
        })
        state["search_results"] = search_result["messages"][-1].content
        status.update(label="✅ **Step 1** — Search complete!", state="complete", expanded=False)

    with st.expander("📋 Search Results", expanded=False):
        st.markdown(state["search_results"])

    # ── STEP 2: Reader Agent ──
    with st.status("📖 **Step 2** — Reader Agent is scraping top sources...", expanded=True) as status:
        reader_agent = build_reader_agent()
        reader_result = reader_agent.invoke({
            "messages": [("user",
                f"You are a specialist in deep content extraction. "
                f"Based on the search results below for '{topic}', "
                f"identify the TOP 3 most authoritative and distinct URLs. "
                f"Use the 'scrape_multiple_urls' tool by passing these 3 URLs as a list of strings.\n\n"
                f"SEARCH RESULTS:\n{state['search_results'][:3000]}"
            )]
        })
        state["scraped_content"] = reader_result["messages"][-1].content
        status.update(label="✅ **Step 2** — Scraping complete!", state="complete", expanded=False)

    with st.expander("🌐 Scraped Content", expanded=False):
        st.markdown(state["scraped_content"][:5000])

    # ── STEP 3: Writer Chain ──
    with st.status("✍️ **Step 3** — Writer is drafting the report...", expanded=True) as status:
        research_combined = (
            f"SEARCH SNIPPETS & TITLES: \n {state['search_results']} \n\n"
            f"DEEP SCRAPED CONTENT FROM PRIMARY SOURCE: \n {state['scraped_content']}"
        )
        state["report"] = writer_chain.invoke({
            "topic": topic,
            "research": research_combined
        })
        status.update(label="✅ **Step 3** — Draft report ready!", state="complete", expanded=False)

    # ── STEP 4: Critic Chain ──
    with st.status("🧐 **Step 4** — Critic is reviewing the report...", expanded=True) as status:
        state["feedback"] = critics_chain.invoke({
            "topic": topic,
            "report": state["report"]
        })
        status.update(label="✅ **Step 4** — Review complete!", state="complete", expanded=False)

    # Record initial score
    state["score_history"].append({
        "round": "Initial Draft",
        "score": extract_score(state["feedback"]),
        "status": extract_status(state["feedback"])
    })

    with st.expander("📝 Critic Feedback — Initial Draft", expanded=False):
        st.markdown(state["feedback"])

    # ── STEP 5: Refinement ──
    MAX_REVISIONS = 3
    state["refinement_count"] = 0
    for revision_round in range(1, MAX_REVISIONS + 1):
        if "NEEDS REVISION" not in state["feedback"]:
            break
            
        with st.status(f"🔄 **Step 5** (Round {revision_round}/{MAX_REVISIONS}) — Refining report based on critic feedback...", expanded=True) as status:
            # Targeted search
            refined_search_agent = build_search_agent()
            refinement_data = refined_search_agent.invoke({
                "messages": [("user",
                    f"Based on the following feedback, conduct targeted research to find missing nuances, "
                    f"specific data, or additional perspectives for the topic '{topic}'.\n\n"
                    f"Feedback:\n{state['feedback']}"
                )]
            })

            # Rewrite (replace targeted data instead of appending to save context window)
            state["report"] = writer_chain.invoke({
                "topic": topic,
                "research": f"{state['search_results']}\n{state['scraped_content']}\n{refinement_data['messages'][-1].content}"
            })

            # Final critique
            state["feedback"] = critics_chain.invoke({
                "topic": topic,
                "report": state["report"]
            })
            state["refinement_count"] = revision_round
            # Record score for this revision
            state["score_history"].append({
                "round": f"Revision {revision_round}",
                "score": extract_score(state["feedback"]),
                "status": extract_status(state["feedback"])
            })
            status.update(label=f"✅ **Step 5** (Round {revision_round}/{MAX_REVISIONS}) — Refinement complete!", state="complete", expanded=False)

        with st.expander(f"📝 Critic Feedback (Revision {revision_round})", expanded=False):
            st.markdown(state["feedback"])

    if state.get("refinement_count", 0) == MAX_REVISIONS and "NEEDS REVISION" in state["feedback"]:
        st.warning("⚠️ Maximum revisions reached. Using the best available report.")

    # ──────────────────────────────────────────
    # Final Report Display
    # ──────────────────────────────────────────
    st.divider()
    st.markdown('<span class="step-badge">FINAL REPORT</span>', unsafe_allow_html=True)
    st.markdown("")

    # ── Score Progression ──
    history = state.get("score_history", [])
    if len(history) > 1:
        st.markdown("##### 📈 Critic Score Progression")
        prog_cols = st.columns(len(history))
        for i, entry in enumerate(history):
            with prog_cols[i]:
                # Compute delta vs previous round
                if i == 0:
                    delta_str = None
                else:
                    try:
                        prev = int(history[i-1]["score"].split("/")[0])
                        curr = int(entry["score"].split("/")[0])
                        delta_val = curr - prev
                        delta_str = f"{'+' if delta_val >= 0 else ''}{delta_val} pts"
                    except Exception:
                        delta_str = None
                status_icon = "✅" if entry["status"] == "APPROVED" else "🔄"
                st.metric(
                    label=f"{status_icon} {entry['round']}",
                    value=entry["score"],
                    delta=delta_str
                )
        st.markdown("")

    # Metrics row
    col1, col2, col3 = st.columns(3)
    word_count = len(state["report"].split())
    final_score = history[-1]["score"] if history else "N/A"

    col1.metric("📊 Word Count", f"{word_count:,}")
    col2.metric("⭐ Final Score", final_score)
    col3.metric("🔄 Refinements", str(state.get("refinement_count", 0)))

    st.markdown("")

    # Render the report
    st.markdown(state["report"])

    # ── Save & Download ──
    st.divider()
    safe_name = sanitize_filename(topic)[:40]
    filename = f"{safe_name}_report.md"

    col_dl, col_save = st.columns(2)
    with col_dl:
        st.download_button(
            label="⬇️ Download Report (.md)",
            data=state["report"],
            file_name=filename,
            mime="text/markdown",
            use_container_width=True,
        )
    with col_save:
        if st.button("💾 Save to reports/ folder", use_container_width=True):
            os.makedirs("reports", exist_ok=True)
            filepath = os.path.join("reports", filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(state["report"])
            st.success(f"Saved to `{filepath}`")

elif run_btn and not topic.strip():
    st.warning("⚠️ Please enter a research topic first.")

else:
    # ── Empty state ──
    st.markdown("")
    st.markdown(
        """
        <div class="result-card" style="text-align: center; padding: 3rem;">
            <p style="font-size: 3rem; margin-bottom: 0.5rem;">🔬</p>
            <p style="color: #a0aec0; font-size: 1.1rem;">
                Enter a topic above and click <strong>Start Research</strong> to begin.
            </p>
            <p style="color: #718096; font-size: 0.9rem;">
                The pipeline will search the web, scrape sources, write a report, and have it peer-reviewed — all automatically.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
