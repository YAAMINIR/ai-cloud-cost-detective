"""
ai_analyzer.py

Sends the scanned Azure resource list to the OpenAI Chat Completions API
(gpt-4o) and returns a structured cost-optimization analysis: summary,
issues (with severity), estimated savings, and actionable Azure CLI fix
commands.
"""

import json
import os
from typing import Any, Dict, List

from openai import OpenAI

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

SYSTEM_PROMPT = """You are a FinOps expert specializing in Azure cost optimization.
You will be given a JSON list of Azure resources from a resource group.
Analyze them for:
- Over-provisioning (VMs, App Services, databases sized larger than needed)
- Unused/idle resources (orphaned disks, unattached public IPs, idle load balancers)
- Misconfigurations (wrong pricing tiers, missing auto-shutdown, no reserved instances)
- Storage & logging costs (excessive log retention, no lifecycle policies)

Respond ONLY with valid JSON matching this exact schema, no markdown fences, no prose:
{
  "summary": "string - 2-3 sentence overview of findings",
  "issues": [
    {
      "resource_name": "string",
      "resource_type": "string",
      "issue_type": "over-provisioned | unused | misconfigured | storage",
      "severity": "high | medium | low",
      "explanation": "string - why this is a cost issue",
      "fix_command": "string - an Azure CLI command that fixes or investigates it"
    }
  ],
  "estimated_savings": "string - e.g. '$120-180/month'"
}
"""


class AIAnalysisError(Exception):
    def __init__(self, message: str, code: str = "ai_analysis_error"):
        super().__init__(message)
        self.message = message
        self.code = code


def _get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise AIAnalysisError(
            "OPENAI_API_KEY is not set. Add it to your .env file.",
            code="missing_api_key",
        )
    return OpenAI(api_key=api_key)


def analyze_resources(resource_group: str, resources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Send resources to OpenAI and return the structured analysis dict."""
    if not resources:
        return {
            "summary": f"No resources found in resource group '{resource_group}'.",
            "issues": [],
            "estimated_savings": "$0/month",
        }

    client = _get_client()

    user_prompt = (
        f"Resource group: {resource_group}\n\n"
        f"Resources ({len(resources)} total):\n"
        f"{json.dumps(resources, indent=2, default=str)}"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
    except Exception as exc:  # openai raises various exception subclasses
        raise AIAnalysisError(f"OpenAI API call failed: {exc}") from exc

    content = response.choices[0].message.content
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise AIAnalysisError(f"Failed to parse AI response as JSON: {exc}") from exc

    parsed.setdefault("summary", "")
    parsed.setdefault("issues", [])
    parsed.setdefault("estimated_savings", "$0/month")
    return parsed
