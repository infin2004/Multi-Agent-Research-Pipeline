import re
from Agents import build_reader_agent, build_search_agent, writer_chain, critics_chain


def extract_score(feedback: str) -> str:
    """Extracts the critic score (e.g. '7/10') from feedback text. Returns 'N/A' if not found."""
    match = re.search(r'\*?\*?Score\*?\*?:\s*(\d+)/10', feedback)
    return f"{match.group(1)}/10" if match else "N/A"


def extract_status(feedback: str) -> str:
    """Extracts APPROVED or NEEDS REVISION from feedback."""
    if "APPROVED" in feedback:
        return "APPROVED"
    elif "NEEDS REVISION" in feedback:
        return "NEEDS REVISION"
    return "UNKNOWN"


def print_score_progression(score_history: list):
    """Prints a formatted score progression table to the terminal."""
    print("\n" + "="*60)
    print("📊  CRITIC SCORE PROGRESSION")
    print("="*60)
    print(f"  {'Round':<22} {'Score':<10} {'Status'}")
    print("  " + "-"*54)
    for entry in score_history:
        status_icon = "✅" if entry["status"] == "APPROVED" else "🔄"
        print(f"  {entry['round']:<22} {entry['score']:<10} {status_icon} {entry['status']}")
    print("="*60)

    # Show improvement arrow if more than one entry
    if len(score_history) > 1:
        scores = [int(e["score"].split("/")[0]) for e in score_history if e["score"] != "N/A"]
        if len(scores) > 1:
            delta = scores[-1] - scores[0]
            arrow = f"⬆️  +{delta}" if delta > 0 else (f"⬇️  {delta}" if delta < 0 else "➡️  No change")
            print(f"  Score change from draft to final: {arrow} points")
            print("="*60)


def run_research_pipeline(topic: str) -> dict:
    
    state = {}
    state["score_history"] = []  # Track critic scores across all rounds

    # --- STEP 1: Search Agent ---
    print("\n" + " ="*50)
    print("step 1 - search agent is working ...")
    print("="*50)

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}. Ensure you provide the full URLs in your response.")]
    })
    
    state["search_results"] = search_result["messages"][-1].content
    print(f"Search complete. Found potential sources.")
    print("\n search result ", state['search_results'])

    # --- STEP 2: Reader Agent (Multi-Source Scraper) ---
    print("\n" + " ="*50)
    print("step 2 - Reader agent is scraping multiple top sources ...")
    print("="*50)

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

    state['scraped_content'] = reader_result["messages"][-1].content
    print("\nscraped content: \n", state['scraped_content'])

    # --- STEP 3: Writer Chain ---
    print("\n" + " ="*50)
    print("step 3 - Writer is drafting the report ...")
    print("="*50)

    research_combined = (
    f"SEARCH SNIPPETS & TITLES: \n {state['search_results']} \n\n"
    f"DEEP SCRAPED CONTENT FROM PRIMARY SOURCE: \n {state['scraped_content']}"
        )

    state['report'] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
        })
    print("\n Final Report\n", state['report'])

    # --- STEP 4: Initial Critique ---
    print("\n" + " ="*50)
    print("step 4 - Critic is reviewing the report ")
    print("="*50)

    state['feedback'] = critics_chain.invoke({"topic": topic, "report": state['report']})
    print(state['feedback'])

    # Record initial score
    initial_score = extract_score(state['feedback'])
    initial_status = extract_status(state['feedback'])
    state["score_history"].append({
        "round": "Initial Draft",
        "score": initial_score,
        "status": initial_status
    })

    # --- STEP 5: THE REFINEMENT LOOP ---
    MAX_REVISIONS = 3
    for revision_round in range(1, MAX_REVISIONS + 1):
        if "NEEDS REVISION" not in state['feedback']:
            print(f"\n✅ Report APPROVED after {revision_round - 1} revision(s).")
            break

        print("\n" + " ="*50)
        print(f"STEP 5 (Round {revision_round}/{MAX_REVISIONS}) - Critic requested more depth. Performing Targeted Research...")
        print("="*50)

        # 1. Targeted Search for "Missing Nuances"
        refined_search_agent = build_search_agent()
        refinement_data = refined_search_agent.invoke({
            "messages": [("user", f"Based on the following feedback, conduct targeted research to find missing nuances, specific data, or additional perspectives for the topic '{topic}'.\n\nFeedback:\n{state['feedback']}")]
        })
        
        # 2. Re-Writing the Report with NEW primary data
        print("Refining the report with primary metrics and fixing citations...")
        # Note: We replace the targeted data instead of appending infinitely to save context window
        state['report'] = writer_chain.invoke({
            "topic": topic,
            "research": f"{state['search_results']}\n{state['scraped_content']}\n{refinement_data['messages'][-1].content}"
        })

        # 3. Critique the refined report
        print("\n" + " ="*50)
        print(f"CRITIQUE AFTER REFINEMENT {revision_round}")
        print("="*50)
        
        state['feedback'] = critics_chain.invoke({"topic": topic, "report": state['report']})
        print(state['feedback'])

        # Record score for this revision round
        state["score_history"].append({
            "round": f"Revision {revision_round}",
            "score": extract_score(state['feedback']),
            "status": extract_status(state['feedback'])
        })

    else:
        print("\n⚠️ Max revisions reached. Saving best available report.")

    # --- PRINT SCORE PROGRESSION ---
    print_score_progression(state["score_history"])

    print("\n" + " ="*50)
    print("FINAL REFINED REPORT")
    print("="*50)
    print(state['report'])

    return state