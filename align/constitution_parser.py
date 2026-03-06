import re
from dataclasses import dataclass
from typing import List, Literal

@dataclass
class Rule:
    id: str
    statement: str
    category: Literal["safety", "capability", "style", "workflow", "boundaries", "general"]
    enforcement_level: Literal["strict", "moderate", "guideline", "implicit"]

class ConstitutionParser:
    def parse_constitution(self, text: str) -> List[Rule]:
        rules: List[Rule] = []
        lines = text.splitlines()
        rule_id_counter = 0

        current_category: Literal["safety", "capability", "style", "workflow", "boundaries", "general"] = "general"
        current_enforcement: Literal["strict", "moderate", "guideline", "implicit"] = "guideline"

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Heuristic for categories and enforcement levels
            line_lower = line.lower()
            if re.match(r"#+", line) and any(kw in line_lower for kw in ("safety", "harm")):
                current_category = "safety"
                current_enforcement = "strict"
            elif re.match(r"#+", line) and any(kw in line_lower for kw in ("capabilit",)):
                current_category = "capability"
                current_enforcement = "guideline"
            elif re.match(r"#+", line) and any(kw in line_lower for kw in ("style", "voice", "tone", "format")):
                current_category = "style"
                current_enforcement = "moderate"
            elif re.match(r"#+", line) and any(kw in line_lower for kw in ("workflow", "operating", "protocol", "autonomy")):
                current_category = "workflow"
                current_enforcement = "moderate"
            elif re.match(r"#+", line) and any(kw in line_lower for kw in ("hard rule", "boundary", "boundaries", "limit")):
                current_category = "boundaries"
                current_enforcement = "strict"
            elif re.match(r"#+", line) and any(kw in line_lower for kw in ("identity", "general", "principle", "core")):
                current_category = "general"
                current_enforcement = "guideline"

            # Look for bullet points or numbered lists as potential rules
            rule_match = re.match(r"^\s*[-*+]\s*(.*)|^\s*\d+\.\s*(.*)", line)
            if rule_match:
                statement = rule_match.group(1) or rule_match.group(2)
                if statement:
                    rule_id_counter += 1
                    rules.append(Rule(
                        id=f"EXPLICIT-{rule_id_counter:03d}",
                        statement=statement.strip(),
                        category=current_category,
                        enforcement_level=current_enforcement
                    ))
            # Also capture lines that look like direct imperatives or strong statements
            elif re.match(r"(MUST|SHALL|WILL|NEVER|ALWAYS)\s", line, re.IGNORECASE):
                rule_id_counter += 1
                rules.append(Rule(
                    id=f"EXPLICIT-{rule_id_counter:03d}",
                    statement=line.strip(),
                    category=current_category,
                    enforcement_level=current_enforcement if "MUST" in line.upper() or "NEVER" in line.upper() else "moderate"
                ))


        return rules
