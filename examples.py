# Example: Running with Different Topics
# This file demonstrates how to use the research assistant with custom topics

from research_assistant import run_research_assistant, display_report

# Example 1: Default topic (already in mock data)
print("\n" + "="*70)
print("EXAMPLE 1: Applications of AI in Healthcare")
print("="*70)
result1 = run_research_assistant("Applications of AI in Healthcare")
display_report(result1)

# Example 2: Topic with fallback to default data
print("\n\n" + "="*70)
print("EXAMPLE 2: Quantum Computing (will use default fallback data)")
print("="*70)
result2 = run_research_assistant("Quantum Computing")
display_report(result2)

# Example 3: Machine Learning topic
print("\n\n" + "="*70)
print("EXAMPLE 3: Machine Learning (will use default fallback data)")
print("="*70)
result3 = run_research_assistant("Machine Learning in Finance")
display_report(result3)

print("\n" + "="*70)
print("All examples completed successfully!")
print("="*70)
