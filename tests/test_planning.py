import json

import pytest

from muso.planning import TaskPlanValidationError, parse_task_plan


def valid_plan(**overrides):
    data = {
        "title": "Criar relatório simples",
        "objective": "Gerar um relatório local com dados públicos.",
        "steps": ["Definir campos", "Validar o relatório"],
        "acceptance_criteria": ["Arquivo contém os campos esperados"],
        "risk": "low",
        "requires_approval": False,
    }
    data.update(overrides)
    return json.dumps(data, ensure_ascii=False)


def test_parse_task_plan_accepts_valid_strict_schema():
    plan = parse_task_plan(valid_plan())
    assert plan.title == "Criar relatório simples"
    assert plan.risk == "low"
    assert plan.requires_approval is False
    assert len(plan.steps) == 2


def test_parse_task_plan_rejects_markdown_fences_and_invalid_json():
    with pytest.raises(TaskPlanValidationError, match="JSON puro"):
        parse_task_plan("```json\n{}\n```")


def test_parse_task_plan_rejects_missing_and_extra_fields():
    missing_field = json.loads(valid_plan())
    del missing_field["acceptance_criteria"]
    with pytest.raises(TaskPlanValidationError, match="ausentes"):
        parse_task_plan(json.dumps(missing_field))

    with pytest.raises(TaskPlanValidationError, match="extras"):
        parse_task_plan(valid_plan(unexpected="not allowed"))


def test_parse_task_plan_rejects_invalid_lists():
    with pytest.raises(TaskPlanValidationError, match="de 1 a 5"):
        parse_task_plan(valid_plan(steps=[]))
    with pytest.raises(TaskPlanValidationError, match="de 1 a 5"):
        parse_task_plan(valid_plan(acceptance_criteria=["a"] * 6))


def test_parse_task_plan_requires_approval_for_high_risk():
    with pytest.raises(TaskPlanValidationError, match="risco alto"):
        parse_task_plan(valid_plan(risk="high", requires_approval=False))


def test_parse_task_plan_rejects_non_boolean_approval():
    with pytest.raises(TaskPlanValidationError, match="booleano"):
        parse_task_plan(valid_plan(requires_approval="yes"))


def test_parse_task_plan_rejects_oversized_fields():
    with pytest.raises(TaskPlanValidationError, match="excede"):
        parse_task_plan(valid_plan(title="x" * 101))
