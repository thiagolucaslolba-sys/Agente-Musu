"""Strict, inert planning proposals returned by an AI provider.

Plans are data only. This module never executes commands, code, or external actions.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any


PLANNER_SYSTEM_PROMPT = """Você é o planejador do Agente Muso.
Retorne somente um objeto JSON válido, sem Markdown, sem cercas de código e sem texto externo.
Use exatamente estas chaves:
{
  "title": "título curto da tarefa",
  "objective": "objetivo claro",
  "steps": ["etapa 1", "etapa 2"],
  "acceptance_criteria": ["critério 1"],
  "risk": "low|medium|high",
  "requires_approval": true
}
Regras:
- Gere de 1 a 5 etapas e de 1 a 5 critérios de aceitação.
- Não inclua comandos de terminal, código executável, scripts, credenciais, tokens ou segredos.
- Não proponha gastos, upgrades, cadastros de cartão, alterações administrativas ou publicação.
- Não presuma acesso a contas, arquivos ou integrações.
- Tarefas de risco alto sempre exigem aprovação explícita.
- Prefira a menor tarefa possível que produza evidência verificável.
- Não diga que executou algo. Você está somente planejando."""


class TaskPlanValidationError(ValueError):
    """Raised when a model response does not match the exact task-plan schema."""


@dataclass(frozen=True, slots=True)
class TaskPlan:
    title: str
    objective: str
    steps: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    risk: str
    requires_approval: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["steps"] = list(self.steps)
        data["acceptance_criteria"] = list(self.acceptance_criteria)
        return data


def _clean_text(value: Any, field: str, *, maximum: int) -> str:
    if not isinstance(value, str):
        raise TaskPlanValidationError(f"{field} deve ser texto.")
    cleaned = " ".join(value.split())
    if not cleaned:
        raise TaskPlanValidationError(f"{field} não pode ficar vazio.")
    if len(cleaned) > maximum:
        raise TaskPlanValidationError(f"{field} excede {maximum} caracteres.")
    return cleaned


def _clean_list(
    value: Any, field: str, *, maximum_items: int, maximum_text: int
) -> tuple[str, ...]:
    if not isinstance(value, list) or not 1 <= len(value) <= maximum_items:
        raise TaskPlanValidationError(
            f"{field} deve conter de 1 a {maximum_items} itens."
        )
    return tuple(
        _clean_text(item, f"{field}[{index}]", maximum=maximum_text)
        for index, item in enumerate(value)
    )


def parse_task_plan(raw: str) -> TaskPlan:
    """Parse and strictly validate the model's raw JSON response."""
    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise TaskPlanValidationError(
            "O planejador não retornou JSON puro válido."
        ) from exc

    if not isinstance(data, dict):
        raise TaskPlanValidationError("O plano deve ser um objeto JSON.")

    expected = {
        "title",
        "objective",
        "steps",
        "acceptance_criteria",
        "risk",
        "requires_approval",
    }
    actual = set(data)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        details = []
        if missing:
            details.append("ausentes: " + ", ".join(missing))
        if extra:
            details.append("extras: " + ", ".join(extra))
        raise TaskPlanValidationError(
            "Formato do plano inválido (" + "; ".join(details) + ")."
        )

    title = _clean_text(data["title"], "title", maximum=100)
    objective = _clean_text(data["objective"], "objective", maximum=500)
    steps = _clean_list(
        data["steps"], "steps", maximum_items=5, maximum_text=240
    )
    acceptance = _clean_list(
        data["acceptance_criteria"],
        "acceptance_criteria",
        maximum_items=5,
        maximum_text=240,
    )

    risk = data["risk"]
    if risk not in {"low", "medium", "high"}:
        raise TaskPlanValidationError("risk deve ser low, medium ou high.")

    requires_approval = data["requires_approval"]
    if not isinstance(requires_approval, bool):
        raise TaskPlanValidationError("requires_approval deve ser booleano.")
    if risk == "high" and not requires_approval:
        raise TaskPlanValidationError(
            "Planos de risco alto precisam exigir aprovação explícita."
        )

    return TaskPlan(
        title=title,
        objective=objective,
        steps=steps,
        acceptance_criteria=acceptance,
        risk=risk,
        requires_approval=requires_approval,
    )


def plan_description(plan: TaskPlan) -> str:
    """Convert a validated plan to inert queue text, never executable input."""
    lines = [
        plan.objective,
        "",
        "Etapas propostas:",
        *[f"- {step}" for step in plan.steps],
        "",
        f"Nível de risco: {plan.risk}",
        (
            "APROVAÇÃO DO FUNDADOR OBRIGATÓRIA antes da execução."
            if plan.requires_approval
            else "Revisar a proposta antes de iniciar."
        ),
        "",
        "Este registro é uma proposta. Não executar comandos ou código gerados.",
    ]
    return "\n".join(lines)


def plan_acceptance(plan: TaskPlan) -> str:
    return "\n".join(f"- {item}" for item in plan.acceptance_criteria)
