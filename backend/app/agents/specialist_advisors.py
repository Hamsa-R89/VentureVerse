"""Six Specialist AI Business Advisors grounded strictly in persisted startup simulation data."""

from __future__ import annotations

import json
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field

from app.agents.business_mentor import CitedMetricItem
from app.agents.provider import AIProvider, AIProviderResult

ADVISOR_ROLE_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "strategy": (
        "Strategy Advisor",
        "Focus on business positioning, market opportunities, competitive differentiation, and long-term strategic direction.",
    ),
    "finance": (
        "Finance Advisor",
        "Focus on cash flow, cost structure, burn rate, cash runway, unit economics, profitability, and financial risk.",
    ),
    "marketing": (
        "Marketing Advisor",
        "Focus on customer segmentation, acquisition strategy, channel allocation, CAC, conversion, and Marketing ROI.",
    ),
    "operations": (
        "Operations Advisor",
        "Focus on operational efficiency, capacity planning, fulfilment rate, resource utilization, and bottleneck resolution.",
    ),
    "hr": (
        "HR Advisor",
        "Focus on workforce planning, team capacity, hiring trade-offs, workload utilization, productivity, and team morale.",
    ),
    "technology": (
        "Technology Advisor",
        "Focus on technology investments, infrastructure efficiency, variable cost reduction, scalability, and reliability.",
    ),
}


def build_advisor_system_instruction(advisor_role: str) -> str:
    title, mandate = ADVISOR_ROLE_DESCRIPTIONS[advisor_role]
    return f"""You are the VentureVerse {title}.

MANDATE:
{mandate}

STRICT GROUNDING & GOVERNANCE RULES:
1. Ground every recommendation strictly in the selected startup's persisted business_state, industry_kpis, decisions, campaigns, crises, recent_company_scenarios, and prior_advisor_advice provided in JSON.
2. Maintain conversation continuity by referencing relevant recent_company_scenarios and prior_advisor_advice when applicable.
3. NEVER invent, guess, or fabricate financial figures, revenue, cash balance, or customer metrics.
4. Place actual persisted numbers in cited_actual_metrics (as metric_name/metric_value pairs) and explicitly label forward-looking hypotheses in assumptions_clearly_labeled.
5. Identify any missing information needed for a stronger decision in missing_information.
6. You CANNOT execute state changes directly; recommend concrete actions the founder can approve and execute in the relevant workspace.
7. Return valid JSON strictly matching the schema."""


class SpecialistAdvisorGeminiSchema(BaseModel):
    """Gemini wire schema using explicit metric key/value items."""

    model_config = ConfigDict(extra="forbid")

    executive_summary: str = Field(min_length=15, max_length=2000)
    recommendations: list[str] = Field(min_length=1)
    cited_actual_metrics: list[CitedMetricItem] = Field(default_factory=list)
    assumptions_clearly_labeled: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    suggested_next_workspace: str = Field(min_length=2, max_length=80)

    def to_domain(self) -> SpecialistAdvisorOutput:
        metrics_map: dict[str, str] = {}
        for item in self.cited_actual_metrics:
            k = item.metric_name.strip()
            v = item.metric_value.strip()
            if k and v:
                metrics_map[k] = v
        return SpecialistAdvisorOutput(
            executive_summary=self.executive_summary,
            recommendations=self.recommendations,
            cited_actual_metrics=metrics_map,
            assumptions_clearly_labeled=self.assumptions_clearly_labeled,
            missing_information=self.missing_information,
            suggested_next_workspace=self.suggested_next_workspace,
        )


class SpecialistAdvisorOutput(BaseModel):
    """Validated domain output returned by a Specialist AI Advisor."""

    model_config = ConfigDict(extra="forbid")
    __gemini_wire_schema__: ClassVar[type[BaseModel]] = SpecialistAdvisorGeminiSchema

    executive_summary: str = Field(min_length=15, max_length=2000)
    recommendations: list[str] = Field(min_length=1)
    cited_actual_metrics: dict[str, str] = Field(default_factory=dict)
    assumptions_clearly_labeled: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    suggested_next_workspace: str = Field(min_length=2, max_length=80)


class SpecialistAdvisorAgent:
    """Executes grounded consultations for any of the 6 specialist business advisors."""

    def consult(
        self,
        *,
        provider: AIProvider,
        advisor_role: str,
        startup_context: dict[str, Any],
        learner_question: str,
    ) -> AIProviderResult[SpecialistAdvisorOutput]:
        user_prompt = json.dumps(
            {
                "task": f"Provide grounded {advisor_role} advisory recommendations for this startup.",
                "advisor_role": advisor_role,
                "founder_question": learner_question,
                "persisted_startup_context": startup_context,
            },
            ensure_ascii=True,
        )
        return provider.generate_structured(
            system_instruction=build_advisor_system_instruction(advisor_role),
            user_prompt=user_prompt,
            response_schema=SpecialistAdvisorOutput,
        )
