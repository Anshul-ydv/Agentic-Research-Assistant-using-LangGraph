# LangGraph Multi-Agent Research Assistant - Implementation Guide

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Component Details](#component-details)
3. [Workflow Execution](#workflow-execution)
4. [State Management](#state-management)
5. [Error Handling](#error-handling)
6. [Extension Guide](#extension-guide)

---

## Architecture Overview

### System Design Pattern

This implementation follows the **Sequential Agent Pattern** where agents process information sequentially, each building upon the previous agent's work.

```
┌─────────────────────────────────────────────────────────────────┐
│                        LangGraph Framework                       │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  StateGraph - Manages workflow and state transitions     │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │  Nodes:                                                  │  │
│  │  • search_agent() → search_results                       │  │
│  │  • summarizer_agent() → summaries                        │  │
│  │  • report_agent() → final_report                         │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Key Design Decisions

1. **Sequential Flow**: Agents execute one after another, not in parallel
   - Simplifies state management
   - Ensures clean data flow
   - Clear debugging path

2. **Shared State Dictionary**: All agents access and modify the same state
   - Agents only add new information
   - No information loss between stages
   - Easy to track workflow progress

3. **Graceful Degradation**: System works with or without LLM API
   - Offline fallback for each agent
   - Consistent output quality
   - No single point of failure

---

## Component Details

### 1. Search Agent Implementation

**Purpose**: Gather relevant information about a topic

**Current Implementation**: Mock data lookup
```python
def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    topic = state.get("topic", "")
    search_results_data = MOCK_SEARCH_DATA.get(topic, default_data)
    
    # Format results
    results_text = [format_result(r) for r in search_results_data]
    
    state["search_results"] = results_text
    return state
```

**Data Format**:
```python
{
    "title": "Source Title",
    "content": "Detailed content..."
}
```

**Output**: `search_results` - List of formatted strings

**Extension**: Real Web Search
```python
from duckduckgo_search import DDGS

def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    topic = state.get("topic", "")
    results = DDGS().text(f"{topic}", max_results=5)
    
    results_text = [f"{r['title']}\n{r['body']}" for r in results]
    state["search_results"] = results_text
    return state
```

---

### 2. Summarizer Agent Implementation

**Purpose**: Condense information into digestible summaries

**Dual-Mode Operation**:

#### Mode 1: With OpenAI API
```python
llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
for result in search_results:
    prompt = f"Summarize: {result}"
    response = llm.invoke([HumanMessage(content=prompt)])
    summary = response.content
    summaries.append(summary)
```

**Advantages**:
- High-quality, context-aware summaries
- Customizable tone and length
- Handles complex content

#### Mode 2: Offline (Fallback)
```python
# Extract first 2-3 sentences
sentences = result.split('. ')[:2]
summary = '. '.join(sentences) + '.'
```

**Advantages**:
- No API dependency
- Instant processing
- Deterministic output

**Prompt Engineering**:
```python
prompt = f"""Please provide a concise summary (2-3 sentences) of:

{result}

Summary:"""
```

The prompt is carefully designed to:
- Specify output length (2-3 sentences)
- Be generic across topics
- Request professional tone

---

### 3. Report Agent Implementation

**Purpose**: Create a structured, professional report

**Report Structure**:
```
1. Executive Summary (2-3 sentences)
2. Key Findings (3-4 bullet points)
3. Implications and Future Directions (2-3 sentences)
4. Conclusion
```

**Template-Based Offline Report** (used when API unavailable):
```python
def _generate_offline_report(topic, summaries, combined):
    report = f"""
═══════════════════════════════════════════════════════════════
RESEARCH REPORT: {topic}
═══════════════════════════════════════════════════════════════

EXECUTIVE SUMMARY
─────────────────────────────────────────────────────────────
{executive_summary}

KEY FINDINGS
─────────────────────────────────────────────────────────────
{formatted_findings}

IMPLICATIONS AND FUTURE DIRECTIONS
─────────────────────────────────────────────────────────────
{implications}

CONCLUSION
─────────────────────────────────────────────────────────────
{conclusion}
"""
    return report
```

---

## Workflow Execution

### Step-by-Step Execution Flow

1. **Initialization**
   ```python
   initial_state = {
       "topic": "Applications of AI in Healthcare",
       "search_results": [],
       "summaries": [],
       "final_report": "",
       "current_step": "initialized"
   }
   ```

2. **Graph Compilation**
   ```python
   graph = workflow.compile()
   ```

3. **Workflow Invocation**
   ```python
   result = graph.invoke(initial_state)
   ```

4. **Agent Execution** (Sequential)

   **Phase 1: Search**
   ```
   Input: {"topic": "..."}
   ↓
   search_agent()
   ↓
   Output: {"search_results": [...], ...}
   ```

   **Phase 2: Summarization**
   ```
   Input: {"search_results": [...], ...}
   ↓
   summarizer_agent()
   ↓
   Output: {"summaries": [...], ...}
   ```

   **Phase 3: Report Generation**
   ```
   Input: {"summaries": [...], ...}
   ↓
   report_agent()
   ↓
   Output: {"final_report": "...", "current_step": "report_complete"}
   ```

### State Mutations During Execution

```python
# Initial
state = {
    "topic": "...",
    "search_results": [],
    "summaries": [],
    "final_report": "",
    "current_step": "initialized"
}

# After search_agent
state["search_results"] = [...5 sources...]
state["current_step"] = "search_complete"

# After summarizer_agent
state["summaries"] = [...5 summaries...]
state["current_step"] = "summarization_complete"

# After report_agent
state["final_report"] = "...full report..."
state["current_step"] = "report_complete"
```

---

## State Management

### State Dictionary Structure

```python
{
    # Input
    "topic": str,                    # Research topic from user
    
    # Intermediate outputs
    "search_results": List[str],     # Formatted search results
    "summaries": List[str],          # Condensed summaries
    
    # Final output
    "final_report": str,             # Comprehensive report
    
    # Metadata
    "current_step": str              # Current workflow status
}
```

### State Access Patterns

**Checking state in agent**:
```python
def agent(state: Dict[str, Any]) -> Dict[str, Any]:
    # Safe access with defaults
    topic = state.get("topic", "")
    results = state.get("search_results", [])
    
    # Modify state
    state["new_field"] = new_value
    
    # Always return the modified state
    return state
```

**State immutability**:
- Each agent receives the complete state
- Agents add new keys (never delete)
- Return modified state dictionary
- LangGraph handles state merging

---

## Error Handling

### Hierarchy of Error Handling

```
┌─────────────────────────────────────┐
│   API Request Fails                 │
├─────────────────────────────────────┤
│   try/except + Print Warning        │
├─────────────────────────────────────┤
│   Fallback Method (Offline Mode)    │
├─────────────────────────────────────┤
│   Template/Default Output           │
├─────────────────────────────────────┤
│   Return Gracefully                 │
└─────────────────────────────────────┘
```

### Implementation Examples

**Summarizer with Error Handling**:
```python
if llm is not None:
    try:
        response = llm.invoke([message])
        summary = response.content
    except Exception as e:
        print(f"⚠ Error: {e}")
        # Fallback
        summary = extract_sentences(result, 2)
else:
    # No LLM available
    summary = extract_sentences(result, 2)
```

**Report Generation with Fallback**:
```python
if llm is not None:
    try:
        response = llm.invoke([message])
        report = response.content
    except Exception as e:
        report = _generate_offline_report(topic, summaries)
else:
    report = _generate_offline_report(topic, summaries)
```

---

## Extension Guide

### Adding a Fourth Agent: Feedback Agent

```python
def feedback_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Validates and enhances the report"""
    report = state.get("final_report", "")
    
    # Check report quality
    if len(report) < 100:
        print("⚠ Report seems incomplete")
    
    # Add metadata
    state["report_metadata"] = {
        "length": len(report),
        "quality_score": 0.85
    }
    
    return state

# Add to workflow
workflow.add_node("feedback", feedback_agent)
workflow.add_edge("report", "feedback")
workflow.add_edge("feedback", END)
```

### Parallel Processing with Conditional Branches

```python
def router_agent(state: Dict[str, Any]) -> str:
    """Decide how to process based on topic"""
    topic = state.get("topic", "")
    
    if "healthcare" in topic.lower():
        return "medical_summary_branch"
    elif "technology" in topic.lower():
        return "tech_summary_branch"
    else:
        return "general_summary_branch"

# Add multiple summarizers
workflow.add_node("summary_medical", medical_summarizer)
workflow.add_node("summary_tech", tech_summarizer)
workflow.add_node("summary_general", general_summarizer)

# Add conditional edges
workflow.add_conditional_edges("search", router_agent)
```

### Integration with External Tools

**DuckDuckGo Search**:
```python
from duckduckgo_search import DDGS

def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    ddgs = DDGS()
    results = ddgs.text(state["topic"], max_results=5)
    
    state["search_results"] = [
        f"{r['title']}\n{r['body']}" for r in results
    ]
    return state
```

**Wikipedia Integration**:
```python
import requests

def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    topic = state["topic"]
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/"
    
    response = requests.get(f"{url}{topic}")
    data = response.json()
    
    state["search_results"] = [
        data.get("extract", "No data found")
    ]
    return state
```

### Using Different LLM Providers

**Anthropic Claude**:
```python
from langchain_anthropic import ChatAnthropic

def get_llm():
    return ChatAnthropic(model="claude-3-sonnet-20240229")
```

**Local Ollama**:
```python
from langchain_community.llms import Ollama

def get_llm():
    return Ollama(model="mistral")
```

**Hugging Face**:
```python
from langchain_huggingface import HuggingFacePipeline

def get_llm():
    return HuggingFacePipeline(model_id="mistral-7b")
```

---

## Performance Optimization

### Caching Summaries

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_summary(text: str) -> str:
    # Cache repeated summaries
    prompt = f"Summarize: {text}"
    return llm.invoke([HumanMessage(content=prompt)]).content
```

### Batch Processing

```python
def summarizer_agent_batch(state: Dict[str, Any]) -> Dict[str, Any]:
    results = state.get("search_results", [])
    
    # Process in batches
    batch_size = 3
    summaries = []
    
    for i in range(0, len(results), batch_size):
        batch = results[i:i+batch_size]
        # Process batch together
        summaries.extend(process_batch(batch))
    
    state["summaries"] = summaries
    return state
```

---

## Debugging Tips

### Enable Verbose Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def search_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.debug(f"Search agent input: {state}")
    # ... agent logic ...
    logger.debug(f"Search agent output: {state}")
    return state
```

### State Inspection

```python
# Print state at each step
def debug_wrapper(agent_func):
    def wrapper(state: Dict[str, Any]) -> Dict[str, Any]:
        print(f"\nBefore {agent_func.__name__}:")
        print(f"  Keys: {state.keys()}")
        result = agent_func(state)
        print(f"After {agent_func.__name__}:")
        print(f"  Keys: {result.keys()}")
        return result
    return wrapper

@debug_wrapper
def search_agent(state): ...
```

---

## Testing Strategy

### Unit Testing Agents

```python
def test_search_agent():
    state = {"topic": "AI", "search_results": [], "summaries": [], ...}
    result = search_agent(state)
    
    assert "search_results" in result
    assert len(result["search_results"]) > 0
    assert result["current_step"] == "search_complete"

def test_summarizer_agent():
    state = {
        "topic": "AI",
        "search_results": ["Content here."] * 2,
        "summaries": []
    }
    result = summarizer_agent(state)
    
    assert len(result["summaries"]) == 2
    assert result["current_step"] == "summarization_complete"
```

### Integration Testing

```python
def test_full_workflow():
    topic = "Test Topic"
    result = run_research_assistant(topic)
    
    assert result["topic"] == topic
    assert result["current_step"] == "report_complete"
    assert len(result["final_report"]) > 100
    assert "RESEARCH REPORT" in result["final_report"]
```

---

## Conclusion

This implementation demonstrates:
- ✅ Agentic workflow orchestration with LangGraph
- ✅ State management across multiple agents
- ✅ Graceful error handling and fallbacks
- ✅ Modular, extensible architecture
- ✅ Production-ready code patterns

The system is ready for extension to more complex scenarios including parallel processing, conditional branching, and integration with external services.
