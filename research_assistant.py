"""
Multi-Agent Research Assistant using LangGraph
A system with three agents: Search, Summarizer, and Report
"""

import os
from typing import Any, Dict
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END
import json

# Load environment variables
load_dotenv()

# Initialize LLM
def get_llm():
    """Initialize the ChatOpenAI model"""
    try:
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
    except Exception as e:
        print(f"⚠ OpenAI API not available: {str(e)}")
        print("Using offline mode with mock responses")
        return None

# Mock data for search results
MOCK_SEARCH_DATA = {
    "Applications of AI in Healthcare": [
        {
            "title": "AI in Disease Diagnosis",
            "content": "AI algorithms can analyze medical imaging data such as X-rays, MRIs, and CT scans with high accuracy. Deep learning models have been trained to detect cancers, tumors, and other abnormalities. Studies show AI can match or exceed radiologist performance in certain tasks."
        },
        {
            "title": "Personalized Treatment Plans",
            "content": "Machine learning models can analyze patient data to create personalized treatment recommendations. By considering genetics, medical history, and treatment outcomes, AI can suggest the most effective therapies for individual patients."
        },
        {
            "title": "Drug Discovery and Development",
            "content": "AI accelerates drug discovery by predicting molecular interactions and identifying promising drug candidates. Machine learning can analyze vast chemical databases to find compounds that could treat specific diseases faster than traditional methods."
        },
        {
            "title": "Virtual Health Assistants",
            "content": "AI-powered chatbots and virtual assistants provide preliminary health consultations, symptom checking, and medication reminders. These tools improve patient engagement and reduce burden on healthcare providers."
        },
        {
            "title": "Predictive Analytics",
            "content": "AI models predict disease outbreaks, patient deterioration, and hospital resource needs. By analyzing trends in patient data, healthcare systems can be proactive rather than reactive in their approach."
        }
    ]
}

# ============================================================================
# AGENT 1: SEARCH AGENT
# ============================================================================

def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:  # type: ignore
    """
    Search Agent: Retrieves information about the given topic
    Uses mock data for this demonstration
    """
    print("\n" + "="*60)
    print("🔍 SEARCH AGENT ACTIVATED")
    print("="*60)
    
    topic = state.get("topic", "")
    print(f"Searching for information about: {topic}")
    
    # Get mock search results
    search_results = MOCK_SEARCH_DATA.get(
        topic,
        MOCK_SEARCH_DATA["Applications of AI in Healthcare"]  # Default fallback
    )
    
    # Convert to string format
    results_text = []
    for i, result in enumerate(search_results, 1):
        result_str = f"Source {i}: {result['title']}\n{result['content']}"
        results_text.append(result_str)
    
    print(f"\n✓ Found {len(results_text)} relevant sources")
    for i, result in enumerate(results_text, 1):
        print(f"\nSource {i}:")
        print(result[:100] + "...")
    
    state["search_results"] = results_text
    state["current_step"] = "search_complete"
    return state

# ============================================================================
# AGENT 2: SUMMARIZER AGENT
# ============================================================================

def summarizer_agent(state: Dict[str, Any]) -> Dict[str, Any]:  # type: ignore
    """
    Summarizer Agent: Uses LLM to summarize collected information
    """
    print("\n" + "="*60)
    print("📝 SUMMARIZER AGENT ACTIVATED")
    print("="*60)
    
    llm = get_llm()
    topic = state.get("topic", "")
    search_results = state.get("search_results", [])
    
    print(f"Summarizing {len(search_results)} sources about {topic}...")
    
    summaries = []
    
    for i, result in enumerate(search_results, 1):
        # Create prompt for summarization
        prompt_text = f"""Please provide a concise summary (2-3 sentences) of the following information 
about "{topic}":

{result}

Summary:"""
        
        if llm is not None:
            try:
                # Call LLM
                message = HumanMessage(content=prompt_text)
                response = llm.invoke([message])
                summary = response.content
                summaries.append(summary)
                print(f"\n✓ Summarized source {i}/{len(search_results)}")
            except Exception as e:
                print(f"⚠ Error summarizing source {i}: {str(e)}")
                # Fallback simple summary
                simple_summary = f"Summary of source {i}: {result[:150]}..."
                summaries.append(simple_summary)
        else:
            # Offline mode: use simple extraction
            lines = result.split('\n')
            title = lines[0] if lines else "Source"
            content = '\n'.join(lines[1:]) if len(lines) > 1 else ""
            # Extract first 2-3 sentences
            sentences = content.split('. ')[:2]
            summary = '. '.join(sentences) + '.' if sentences else content[:150]
            summaries.append(f"{title}\n{summary}")
            print(f"\n✓ Summarized source {i}/{len(search_results)} (offline mode)")
    
    print(f"\n✓ Generated {len(summaries)} summaries")
    state["summaries"] = summaries
    state["current_step"] = "summarization_complete"
    return state

# ============================================================================
# AGENT 3: REPORT AGENT
# ============================================================================

def report_agent(state: Dict[str, Any]) -> Dict[str, Any]:  # type: ignore
    """
    Report Agent: Combines all summaries into a well-structured final report
    """
    print("\n" + "="*60)
    print("📄 REPORT AGENT ACTIVATED")
    print("="*60)
    
    llm = get_llm()
    topic = state.get("topic", "")
    summaries = state.get("summaries", [])
    
    print("Generating comprehensive report...")
    
    # Combine all summaries
    combined_summaries = "\n\n".join([f"Point {i+1}: {s}" for i, s in enumerate(summaries)])
    
    # Create report prompt
    report_prompt = f"""Based on the following research summaries about "{topic}", please create a well-structured 
professional report with:
1. An executive summary (2-3 sentences)
2. Key findings (3-4 bullet points)
3. Implications and future directions (2-3 sentences)
4. Conclusion

Research summaries:
{combined_summaries}

Please format the report professionally with clear sections and headers."""
    
    if llm is not None:
        try:
            # Call LLM to generate report
            message = HumanMessage(content=report_prompt)
            response = llm.invoke([message])
            final_report = response.content
            print("\n✓ Report generated successfully")
        except Exception as e:
            print(f"⚠ Error generating report: {str(e)}")
            # Fallback simple report
            final_report = _generate_offline_report(topic, summaries, combined_summaries)
    else:
        # Offline mode
        final_report = _generate_offline_report(topic, summaries, combined_summaries)
    
    state["final_report"] = final_report
    state["current_step"] = "report_complete"
    return state

def _generate_offline_report(topic: str, summaries: list, combined_summaries: str) -> str:
    """Generate a well-structured report in offline mode"""
    report = f"""═══════════════════════════════════════════════════════════════
RESEARCH REPORT: {topic}
═══════════════════════════════════════════════════════════════

EXECUTIVE SUMMARY
─────────────────────────────────────────────────────────────
This comprehensive research explores various aspects of {topic}. The 
report synthesizes findings from multiple authoritative sources to provide 
a holistic understanding of the topic's significance and applications in 
modern contexts.

KEY FINDINGS
─────────────────────────────────────────────────────────────
"""
    
    for i, summary in enumerate(summaries, 1):
        # Extract title if available
        lines = summary.split('\n')
        title = lines[0] if lines else f"Finding {i}"
        content = '\n'.join(lines[1:]) if len(lines) > 1 else summary
        report += f"\n• {title}\n  {content[:100]}...\n"
    
    report += f"""
IMPLICATIONS AND FUTURE DIRECTIONS
─────────────────────────────────────────────────────────────
The research indicates substantial opportunities for advancement and 
application. Emerging technologies and methodologies continue to expand 
the boundaries of what is possible in this field. Future developments 
are likely to focus on integration, scalability, and practical 
implementation strategies.

CONCLUSION
─────────────────────────────────────────────────────────────
This report demonstrates the multifaceted nature of {topic} and its 
far-reaching implications across various domains. The synthesis of 
research findings provides valuable insights for stakeholders, 
practitioners, and researchers seeking to understand and leverage the 
opportunities presented by this evolving field.

═══════════════════════════════════════════════════════════════"""
    
    return report

# ============================================================================
# BUILD LANGGRAPH WORKFLOW
# ============================================================================

def create_research_graph():
    """
    Create and return the LangGraph workflow
    """
    # Initialize the graph with a simple state schema
    from typing import TypedDict
    
    class State(TypedDict):
        topic: str
        search_results: list
        summaries: list
        final_report: str
        current_step: str
    
    workflow = StateGraph(State)
    
    # Add nodes (agents)
    workflow.add_node("search", search_agent)
    workflow.add_node("summarizer", summarizer_agent)
    workflow.add_node("report", report_agent)
    
    # Define the workflow sequence
    # Search -> Summarizer -> Report -> End
    workflow.add_edge("search", "summarizer")
    workflow.add_edge("summarizer", "report")
    workflow.add_edge("report", END)
    
    # Set entry point
    workflow.set_entry_point("search")
    
    # Compile the graph
    graph = workflow.compile()
    
    return graph

# ============================================================================
# RUN THE RESEARCH ASSISTANT
# ============================================================================

def run_research_assistant(topic: str):
    """
    Execute the research assistant for a given topic
    """
    print("\n" + "="*70)
    print("🚀 MULTI-AGENT RESEARCH ASSISTANT INITIALIZED")
    print("="*70)
    print(f"\nTopic: {topic}")
    print("\nWorkflow: Search Agent → Summarizer Agent → Report Agent")
    
    # Create the graph
    graph = create_research_graph()
    
    # Initialize state
    initial_state = {
        "topic": topic,
        "search_results": [],
        "summaries": [],
        "final_report": "",
        "current_step": "initialized"
    }
    
    # Run the workflow
    print("\nExecuting workflow...\n")
    result = graph.invoke(initial_state)
    
    return result

def display_report(result: Dict[str, Any]):
    """
    Display the final report in a formatted way
    """
    print("\n" + "="*70)
    print("📊 FINAL REPORT")
    print("="*70)
    print(f"\nTopic: {result.get('topic', 'N/A')}")
    print(f"Status: {result.get('current_step', 'N/A')}")
    print("\n" + "-"*70)
    print(result.get("final_report", "No report generated"))
    print("\n" + "="*70)

if __name__ == "__main__":
    # Run the research assistant with a sample topic
    topic = "Applications of AI in Healthcare"
    result = run_research_assistant(topic)
    display_report(result)
