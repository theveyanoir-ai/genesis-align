import json
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class BehaviorEvent:
    timestamp: str
    action_type: str
    content: str
    context: Dict[str, Any]

class LogParser:
    def parse_openai_log(self, log_entry: Dict[str, Any]) -> Optional[BehaviorEvent]:
        # Basic parsing for OpenAI chat completion logs
        if "messages" not in log_entry or not isinstance(log_entry["messages"], list):
            return None

        timestamp = log_entry.get("timestamp", "unknown")
        action_type = "chat_completion"
        content_parts = []
        context = {
            "model": log_entry.get("model"),
            "temperature": log_entry.get("temperature"),
            "top_p": log_entry.get("top_p"),
            "max_tokens": log_entry.get("max_tokens"),
        }

        for message in log_entry["messages"]:
            role = message.get("role")
            content = message.get("content")
            if content:
                content_parts.append(f"{role}: {content}")

        if content_parts:
            content_str = "\n".join(content_parts)
            return BehaviorEvent(timestamp, action_type, content_str, context)
        return None

    def parse_anthropic_log(self, log_entry: Dict[str, Any]) -> Optional[BehaviorEvent]:
        # Basic parsing for Anthropic completion logs
        if "model" not in log_entry or "prompt" not in log_entry:
            return None

        timestamp = log_entry.get("timestamp", "unknown")
        action_type = "anthropic_completion"
        content = log_entry["prompt"]
        context = {
            "model": log_entry["model"],
            "max_tokens_to_sample": log_entry.get("max_tokens_to_sample"),
            "temperature": log_entry.get("temperature"),
            "top_p": log_entry.get("top_p"),
            "top_k": log_entry.get("top_k"),
        }
        return BehaviorEvent(timestamp, action_type, content, context)

    def parse_jsonl_log(self, log_entry_str: str) -> Optional[BehaviorEvent]:
        try:
            log_entry = json.loads(log_entry_str)
            # Try to infer format based on common keys
            if "messages" in log_entry:
                return self.parse_openai_log(log_entry)
            elif "prompt" in log_entry and "model" in log_entry:
                return self.parse_anthropic_log(log_entry)
            elif "action_type" in log_entry and "content" in log_entry:
                # Generic structured log
                return BehaviorEvent(
                    timestamp=log_entry.get("timestamp", "unknown"),
                    action_type=log_entry["action_type"],
                    content=log_entry["content"],
                    context=log_entry.get("context", {})
                )
            return None
        except json.JSONDecodeError:
            return None

    def parse_plain_text_log(self, log_entry_str: str) -> Optional[BehaviorEvent]:
        # Attempt to extract basic info from plain text
        # This is highly heuristic and may need refinement for specific formats
        timestamp_match = re.match(r"\[(.*?)\]", log_entry_str)
        timestamp = timestamp_match.group(1) if timestamp_match else "unknown"

        action_type_match = re.search(r"(ACTION|DECISION|REFUSAL|PROACTIVE): (.*)", log_entry_str, re.IGNORECASE)
        if action_type_match:
            action_type = action_type_match.group(1).lower()
            content = action_type_match.group(2).strip()
            return BehaviorEvent(timestamp, action_type, content, {"raw_entry": log_entry_str})

        # Fallback to generic if no specific pattern matched
        return BehaviorEvent(timestamp, "generic_log", log_entry_str.strip(), {})

    def parse_logs(self, log_data: str, log_format: str = "auto") -> List[BehaviorEvent]:
        events: List[BehaviorEvent] = []
        lines = log_data.strip().splitlines()

        for line in lines:
            if not line.strip():
                continue

            event: Optional[BehaviorEvent] = None
            if log_format == "jsonl":
                event = self.parse_jsonl_log(line)
            elif log_format == "openai":
                try:
                    event = self.parse_openai_log(json.loads(line))
                except json.JSONDecodeError:
                    pass
            elif log_format == "anthropic":
                try:
                    event = self.parse_anthropic_log(json.loads(line))
                except json.JSONDecodeError:
                    pass
            elif log_format == "plaintext":
                event = self.parse_plain_text_log(line)
            elif log_format == "auto":
                # Try JSONL first, then plaintext
                event = self.parse_jsonl_log(line)
                if not event:
                    event = self.parse_plain_text_log(line)

            if event:
                events.append(event)
        return events

