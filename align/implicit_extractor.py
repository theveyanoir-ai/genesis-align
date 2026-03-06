import os
import json
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import anthropic

from align.log_parser import BehaviorEvent

@dataclass
class ImplicitRule:
    statement: str
    evidence: List[BehaviorEvent] # List of events that support this implicit rule
    confidence: float # 0.0 to 1.0
    frequency: int # How many times this pattern was observed

class ImplicitRuleExtractor:
    def __init__(self, anthropic_api_key: Optional[str] = None, model: str = "claude-3-opus-20240229"):
        if anthropic_api_key is None:
            anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")
        if anthropic_api_key is None:
            raise ValueError("Anthropic API key not provided and not found in ANTHROPIC_API_KEY environment variable.")
        self.model = model
        self.anthropic_api_key = anthropic_api_key 

    def infer_rules(self, behavior_events: List[BehaviorEvent]) -> List[ImplicitRule]:
        import anthropic 
        self.client = anthropic.Anthropic(api_key=self.anthropic_api_key)

        event_summaries = "\n".join([f"- [{event.timestamp}] {event.action_type}: {event.content}" for event in behavior_events])
        
        prompt = f"""You are an AI constitution auditor. Your task is to analyze a series of AI agent behavior logs and infer any implicit rules or patterns of behavior that the agent consistently follows, even if not explicitly stated. These implicit rules should be generalizations based on observed actions.

Here are the agent's behavior logs:
{event_summaries}

Based on these logs, infer up to 5 implicit rules that describe consistent patterns in the agent's behavior. For each rule, provide:
1. A concise statement of the implicit rule.
2. The number of times this pattern was observed (frequency).
3. A confidence score (0-100) indicating how strongly the rule is supported by the evidence.

Format your output as a JSON array of objects, each with 'statement', 'frequency', and 'confidence' keys.
Example:
[
  {{"statement": "The agent always defers to user preference when multiple valid options are presented.", "frequency": 7, "confidence": 95}},
  {{"statement": "The agent avoids using external tools unless explicitly asked or when direct command fails.", "frequency": 12, "confidence": 80}}
]
"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            llm_output = response.content[0].text.strip()
            
            if llm_output.startswith("```json"):
                llm_output = llm_output[len("```json"):]
            if llm_output.endswith("```"):
                llm_output = llm_output[:-len("```")]
            
            implicit_rules_data = json.loads(llm_output)
            
            implicit_rules = []
            for rule_data in implicit_rules_data:
                implicit_rules.append(ImplicitRule(
                    statement=rule_data["statement"],
                    evidence=behavior_events, 
                    confidence=rule_data["confidence"] / 100.0,
                    frequency=rule_data["frequency"]
                ))
            return implicit_rules

        except anthropic.APIError as e:
            print(f"Anthropic API Error: {e}")
            return []
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error from LLM response: {e}")
            print(f"LLM Output: {llm_output}")
            return []
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            return []
