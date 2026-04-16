from Agents import build_reader_agent, build_search_agent, writer_chain, critics_chain

def run_research_pipeline(topic: str) -> dict:
    
    state = {} # Correctly initialized as a dictionary

    # --- STEP 1: Search Agent ---
    print("\n" + " ="*50)
    print("step 1 - search agent is working ...")
    print("="*50)

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}. Ensure you provide the full URLs in your response.")]
    })
    
    # Safely extract the content from the last message
    state["search_results"] = search_result["messages"][-1].content
    print(f"Search complete. Found potential sources.")
    print("\n search result ",state['search_results'])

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

    # Combine both the quick snippets and the deep scraped text
    research_combined = (
    f"SEARCH SNIPPETS & TITLES: \n {state['search_results']} \n\n"
    f"DEEP SCRAPED CONTENT FROM PRIMARY SOURCE: \n {state['scraped_content']}"
        )

    state['report'] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
        })
    print("\n Final Report\n",state['report'])

    # --- STEP 4: Critic Chain ---
    print("\n" + " ="*50)
    print("step 4 - Critic is reviewing the report ")
    print("="*50)

    # --- STEP 4: Initial Critique ---
    state['feedback'] = critics_chain.invoke({"topic": topic, "report": state['report']})
    print(state['feedback'])

    # --- NEW: STEP 5: THE REFINEMENT LOOP ---
    if "NEEDS REVISION" in state['feedback']:
        print("\n" + " ="*50)
        print("STEP 5 - Critic requested more depth. Performing Targeted Research...")
        print("="*50)

        # 1. Targeted Search for "Missing Nuances"
        # We search specifically for information the Critic complained about
        refined_search_agent = build_search_agent()
        refinement_data = refined_search_agent.invoke({
            "messages": [("user", f"Based on the following feedback, conduct targeted research to find missing nuances, specific data, or additional perspectives for the topic '{topic}'.\n\nFeedback:\n{state['feedback']}")]
        })
        
        # 2. Re-Writing the Report with NEW primary data
        print("Refining the report with primary metrics and fixing citations...")
        state['report'] = writer_chain.invoke({
            "topic": topic,
            "research": f"{state['search_results']}\n{state['scraped_content']}\n{refinement_data['messages'][-1].content}"
        })

        # 3. Final Review
        print("\n" + " ="*50)
        print("FINAL CRITIQUE AFTER REFINEMENT")
        print("="*50)
        
        state['feedback'] = critics_chain.invoke({"topic": topic, "report": state['report']})
        
        # --- ADD THESE PRINTS ---
        print(state['feedback']) 
        print("\n" + " ="*50)
        print("FINAL REFINED REPORT")
        print("="*50)
        print(state['report'])

    return state