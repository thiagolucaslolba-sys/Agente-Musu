"""Command-line interface for the Agente Muso task queue and AI providers."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

from .budget import UsageBudget, UsageBudgetError, estimate_input_tokens
from .planning import (
    PLANNER_SYSTEM_PROMPT,
    TaskPlanValidationError,
    parse_task_plan,
    plan_acceptance,
    plan_description,
)
from .queue import TaskQueue, TaskQueueError, VALID_STATUSES
from .report import TaskReportError, render_task_report


def __getattr__(name: str):
    """Load provider classes only when legacy imports or provider commands need them."""
    if name in {"GeminiProvider", "GroqProvider", "GenerationRequest", "ProviderError"}:
        from . import providers

        return getattr(providers, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _queue_from_environment() -> TaskQueue:
    path = Path(os.getenv("MUSO_QUEUE_FILE", "data/queue.json"))
    return TaskQueue(path)


def _provider_from_name(name: str):
    from .providers import GeminiProvider, GroqProvider

    if name == "gemini":
        return GeminiProvider.from_environment()
    return GroqProvider.from_environment()


def _print_budget_status(budget: UsageBudget) -> None:
    snapshot = budget.snapshot()
    totals = snapshot["totals"]
    limits = snapshot["limits"]
    print(f"Orçamento diário UTC — {snapshot['date_utc']}")
    print(
        f"Chamadas: {totals['calls']}/{limits['calls_per_day']} "
        f"(falhas: {totals['failed_calls']})"
    )
    print(
        "Tokens de entrada (estimativa/uso reportado): "
        f"{totals['effective_input_tokens']}/{limits['input_tokens_per_day']}"
    )
    print(
        "Tokens de saída (reserva/uso reportado): "
        f"{totals['effective_output_tokens']}/{limits['output_tokens_per_day']}"
    )
    print(
        "Limite de saída por chamada: "
        f"{limits['output_tokens_per_call']} tokens"
    )
    monitored_limits = (
        ("chamadas", totals["calls"], limits["calls_per_day"]),
        (
            "tokens de entrada",
            totals["effective_input_tokens"],
            limits["input_tokens_per_day"],
        ),
        (
            "tokens de saída",
            totals["effective_output_tokens"],
            limits["output_tokens_per_day"],
        ),
    )
    for label, used, limit in monitored_limits:
        if used * 100 >= limit * 80:
            percentage = used * 100 // limit
            print(f"AVISO: {label}: {used}/{limit} ({percentage}%) do limite diário.")
    for name, usage in snapshot["providers"].items():
        print(
            f"- {name}: {usage['calls']} chamadas; "
            f"entrada estimada {usage['estimated_input_tokens']}; "
            f"entrada reportada {usage['reported_input_tokens']}; "
            f"saída reservada {usage['reserved_output_tokens']}; "
            f"saída reportada {usage['reported_output_tokens']}"
        )


def _print_dry_run(preview: dict[str, object], *, enqueue_requested: bool = False) -> None:
    """Display a read-only budget preview for ask/plan."""
    snapshot = preview["snapshot"]
    totals = snapshot["totals"]
    limits = snapshot["limits"]

    print("DRY-RUN — nenhuma chamada de rede foi realizada.")
    print(f"Provedor selecionado (credenciais não verificadas): {preview['provider']}")
    print(f"Entrada estimada: {preview['estimated_input_tokens']} tokens (estimativa local)")
    print(f"Saída máxima solicitada: {preview['max_output_tokens']} tokens")
    print(
        f"Orçamento diário UTC ({snapshot['date_utc']}): "
        f"chamadas {totals['calls']}/{limits['calls_per_day']}; "
        f"entrada {totals['effective_input_tokens']}/"
        f"{limits['input_tokens_per_day']}; "
        f"saída {totals['effective_output_tokens']}/"
        f"{limits['output_tokens_per_day']}."
    )
    print(f"Limite de saída por chamada: {limits['output_tokens_per_call']} tokens")
    if preview["allowed"]:
        print("Resultado: dentro dos limites atuais; a chamada real não foi executada.")
    else:
        print(f"Resultado: BLOQUEADO — {preview['reason']}")
    if enqueue_requested:
        print("Observação: --enqueue não tem efeito no dry-run; nenhum plano foi gerado ou enfileirado.")


def _record_usage(budget, reservation, result) -> None:
    budget.record_result(
        reservation,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="muso",
        description="Central de tarefas do Agente Muso (sem API externa por padrão).",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("status", help="Mostra o resumo da fila.")
    commands.add_parser("budget", help="Mostra o orçamento local diário de chamadas e tokens.")

    report_parser = commands.add_parser(
        "report", help="Mostra um relatório local e somente leitura de uma tarefa."
    )
    report_parser.add_argument("--task", dest="task_id", required=True)
    report_parser.add_argument(
        "--summary", action="store_true", help="Exibe somente status, bloqueios e próximo passo."
    )

    list_parser = commands.add_parser("list", help="Lista tarefas cadastradas.")
    list_parser.add_argument("--status", choices=sorted(VALID_STATUSES))

    add_parser = commands.add_parser("add", help="Adiciona uma tarefa à fila.")
    add_parser.add_argument("title")
    add_parser.add_argument("--description", default="")
    add_parser.add_argument("--acceptance", default="")

    commands.add_parser("next", help="Inicia ou mostra a tarefa ativa.")

    complete_parser = commands.add_parser("complete", help="Conclui uma tarefa ativa.")
    complete_parser.add_argument("task_id")

    block_parser = commands.add_parser("block", help="Bloqueia uma tarefa com justificativa.")
    block_parser.add_argument("task_id")
    block_parser.add_argument("--reason", required=True)

    ask_parser = commands.add_parser(
        "ask",
        help="Envia uma pergunta a um provedor selecionado (exige habilitação explícita e chave).",
    )
    ask_parser.add_argument("prompt", nargs="+")
    ask_parser.add_argument(
        "--provider",
        choices=("groq", "gemini"),
        default="groq",
        help="Provedor de IA (padrão: groq).",
    )
    ask_parser.add_argument(
        "--system",
        default="Você é o assistente técnico do Agente Muso. Responda de forma objetiva.",
    )
    ask_parser.add_argument("--max-output-tokens", type=int, default=512)
    ask_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula a verificação do orçamento sem rede nem gravação de uso.",
    )

    plan_parser = commands.add_parser(
        "plan",
        help="Gera um plano JSON validado; nunca executa os passos.",
    )
    plan_parser.add_argument("prompt", nargs="+")
    plan_parser.add_argument(
        "--provider",
        choices=("groq", "gemini"),
        required=True,
        help="Provedor de IA selecionado explicitamente.",
    )
    plan_parser.add_argument("--max-output-tokens", type=int, default=512)
    plan_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula a verificação do orçamento sem rede nem gravação de uso.",
    )
    plan_parser.add_argument(
        "--enqueue",
        action="store_true",
        help="Salva o plano como tarefa pendente; não inicia nem executa.",
    )

    collab_parser = commands.add_parser(
        "collab",
        help="Executa uma análise e uma revisão entre dois provedores escolhidos explicitamente.",
    )
    collab_parser.add_argument("prompt", nargs="+")
    collab_parser.add_argument("--primary", choices=("groq", "gemini"), required=True)
    collab_parser.add_argument("--reviewer", choices=("groq", "gemini"), required=True)
    collab_parser.add_argument(
        "--max-output-tokens",
        type=int,
        default=128,
        help="Reserva máxima de saída para cada uma das duas chamadas (padrão: 128).",
    )
    collab_parser.add_argument(
        "--save-content",
        action="store_true",
        help="Salva localmente as saídas (nunca os prompts); pode registrar conteúdo sensível.",
    )

    collab_report_parser = commands.add_parser(
        "collab-report",
        help="Consulta um relatório local de colaboração, sem rede ou provedores.",
    )
    collab_report_parser.add_argument("--id", dest="report_id", required=True)
    collab_report_parser.add_argument("--summary", action="store_true")

    return parser


def _run_collaboration(args, parser: argparse.ArgumentParser) -> int:
    from .collab_reports import (
        CollaborationReportError,
        CollaborationReportStore,
        utc_now,
    )
    from .providers import GenerationRequest, ProviderError

    if args.primary == args.reviewer:
        parser.error("Escolha dois provedores diferentes para a colaboração.")

    original_prompt = " ".join(args.prompt)
    primary_system = (
        "Você é o analista principal do Agente Muso. "
        "Produza uma análise objetiva, verificável e curta. "
        "Não execute ações nem afirme que algo foi executado."
    )
    review_system = (
        "Você é o revisor independente do Agente Muso. "
        "Revise criticamente a análise recebida: identifique erros, lacunas, "
        "riscos e melhorias. Diferencie fatos de hipóteses. "
        "Não execute ações nem invente validações."
    )
    primary_request = GenerationRequest(
        system_prompt=primary_system,
        user_prompt=original_prompt,
        max_output_tokens=args.max_output_tokens,
    )

    try:
        report_store = CollaborationReportStore.from_environment()
        report = report_store.create(
            primary_provider=args.primary,
            reviewer_provider=args.reviewer,
            primary_estimated_input_tokens=estimate_input_tokens(
                primary_request.system_prompt, primary_request.user_prompt
            ),
            max_output_tokens=args.max_output_tokens,
            save_content=args.save_content,
        )
    except (CollaborationReportError, UsageBudgetError, ValueError) as exc:
        parser.exit(2, f"Não foi possível iniciar o relatório de colaboração: {exc}\n")

    report_id = report["id"]

    def report_notice() -> None:
        print(
            f"Relatório local: {report_id} "
            f"(consulta: muso collab-report --id {report_id})",
            file=sys.stderr,
        )

    if args.save_content:
        print(
            "AVISO: --save-content grava as saídas localmente (máx. 12.000 caracteres por etapa). "
            "As saídas podem conter dados privados; prompts e credenciais nunca são gravados.",
            file=sys.stderr,
        )

    try:
        budget = UsageBudget.from_environment()
        primary_provider = _provider_from_name(args.primary)
        report["primary"]["provider"] = primary_provider.name
        provider_model = getattr(primary_provider, "model", None)
        if isinstance(provider_model, str) and provider_model.strip():
            report["primary"]["model"] = provider_model.strip()[:128]
        primary_reservation = budget.reserve(
            primary_provider.name,
            primary_request.system_prompt,
            primary_request.user_prompt,
            primary_request.max_output_tokens,
        )
        report["primary"]["reserved_output_tokens"] = primary_request.max_output_tokens
    except (ProviderError, UsageBudgetError, ValueError) as exc:
        report["primary"]["status"] = (
            "blocked" if isinstance(exc, UsageBudgetError) else "failed"
        )
        report["primary"]["finished_at"] = utc_now()
        report["primary"]["error_type"] = type(exc).__name__
        report["status"] = (
            "blocked" if isinstance(exc, UsageBudgetError) else "failed"
        )
        report_store.update(report)
        report_notice()
        parser.exit(2, f"Colaboração interrompida antes da análise: {exc}\n")

    report["primary"]["status"] = "running"
    report["primary"]["started_at"] = utc_now()
    report_store.update(report)
    try:
        primary_result = primary_provider.generate(primary_request)
    except ProviderError as exc:
        try:
            budget.record_failure(primary_reservation)
        except UsageBudgetError:
            pass
        report["primary"]["status"] = "failed"
        report["primary"]["finished_at"] = utc_now()
        report["primary"]["error_type"] = type(exc).__name__
        report["status"] = "failed"
        report_store.update(report)
        report_notice()
        parser.exit(2, f"Colaboração interrompida antes da revisão: {exc}\n")

    try:
        _record_usage(budget, primary_reservation, primary_result)
    except UsageBudgetError as exc:
        report["primary"]["status"] = "succeeded"
        report["primary"]["model"] = primary_result.model[:128]
        report["primary"]["reported_input_tokens"] = primary_result.input_tokens
        report["primary"]["reported_output_tokens"] = primary_result.output_tokens
        report["primary"]["finished_at"] = utc_now()
        if args.save_content:
            report["primary"]["output"] = primary_result.text[:12_000]
            report["primary"]["output_truncated"] = len(primary_result.text) > 12_000
        report["status"] = "partial"
        report["reviewer"]["status"] = "blocked"
        report["reviewer"]["error_type"] = type(exc).__name__
        report["reviewer"]["finished_at"] = utc_now()
        report_store.update(report)
        print(f"ANÁLISE PRIMÁRIA ({primary_result.provider})\n{primary_result.text}")
        print(
            f"REVISÃO NÃO EXECUTADA: falha ao registrar orçamento ({type(exc).__name__}).",
            file=sys.stderr,
        )
        report_notice()
        return 3

    report["primary"]["status"] = "succeeded"
    report["primary"]["model"] = primary_result.model[:128]
    report["primary"]["reported_input_tokens"] = primary_result.input_tokens
    report["primary"]["reported_output_tokens"] = primary_result.output_tokens
    report["primary"]["finished_at"] = utc_now()
    if args.save_content:
        report["primary"]["output"] = primary_result.text[:12_000]
        report["primary"]["output_truncated"] = len(primary_result.text) > 12_000
    report_store.update(report)

    reviewer_prompt = (
        "Solicitação original:\n"
        f"{original_prompt}\n\n"
        "Análise do primeiro provedor:\n"
        f"{primary_result.text}\n\n"
        "Faça uma revisão independente da análise acima."
    )
    try:
        reviewer_request = GenerationRequest(
            system_prompt=review_system,
            user_prompt=reviewer_prompt,
            max_output_tokens=args.max_output_tokens,
        )
        report["reviewer"]["estimated_input_tokens"] = estimate_input_tokens(
            reviewer_request.system_prompt, reviewer_request.user_prompt
        )
        reviewer_provider = _provider_from_name(args.reviewer)
        report["reviewer"]["provider"] = reviewer_provider.name
        provider_model = getattr(reviewer_provider, "model", None)
        if isinstance(provider_model, str) and provider_model.strip():
            report["reviewer"]["model"] = provider_model.strip()[:128]
        reviewer_reservation = budget.reserve(
            reviewer_provider.name,
            reviewer_request.system_prompt,
            reviewer_request.user_prompt,
            reviewer_request.max_output_tokens,
        )
        report["reviewer"]["reserved_output_tokens"] = reviewer_request.max_output_tokens
    except (ProviderError, UsageBudgetError, ValueError) as exc:
        report["reviewer"]["status"] = (
            "blocked" if isinstance(exc, UsageBudgetError) else "failed"
        )
        report["reviewer"]["finished_at"] = utc_now()
        report["reviewer"]["error_type"] = type(exc).__name__
        report["status"] = "partial"
        report_store.update(report)
        print(f"ANÁLISE PRIMÁRIA ({primary_result.provider})\n{primary_result.text}")
        print(f"REVISÃO NÃO EXECUTADA: {exc}", file=sys.stderr)
        report_notice()
        return 3

    report["reviewer"]["status"] = "running"
    report["reviewer"]["started_at"] = utc_now()
    report_store.update(report)
    try:
        reviewer_result = reviewer_provider.generate(reviewer_request)
    except ProviderError as exc:
        try:
            budget.record_failure(reviewer_reservation)
        except UsageBudgetError:
            pass
        report["reviewer"]["status"] = "failed"
        report["reviewer"]["finished_at"] = utc_now()
        report["reviewer"]["error_type"] = type(exc).__name__
        report["status"] = "partial"
        report_store.update(report)
        print(f"ANÁLISE PRIMÁRIA ({primary_result.provider})\n{primary_result.text}")
        print(f"REVISÃO FALHOU ({reviewer_provider.name}): {exc}", file=sys.stderr)
        report_notice()
        return 3

    try:
        _record_usage(budget, reviewer_reservation, reviewer_result)
    except UsageBudgetError as exc:
        report["reviewer"]["status"] = "succeeded"
        report["reviewer"]["model"] = reviewer_result.model[:128]
        report["reviewer"]["reported_input_tokens"] = reviewer_result.input_tokens
        report["reviewer"]["reported_output_tokens"] = reviewer_result.output_tokens
        report["reviewer"]["finished_at"] = utc_now()
        if args.save_content:
            report["reviewer"]["output"] = reviewer_result.text[:12_000]
            report["reviewer"]["output_truncated"] = len(reviewer_result.text) > 12_000
        report["status"] = "partial"
        report_store.update(report)
        print(f"ANÁLISE PRIMÁRIA ({primary_result.provider})\n{primary_result.text}")
        print(f"\nREVISÃO INDEPENDENTE ({reviewer_result.provider})\n{reviewer_result.text}")
        print(f"AVISO: falha ao registrar orçamento ({type(exc).__name__}).", file=sys.stderr)
        report_notice()
        return 3

    report["reviewer"]["status"] = "succeeded"
    report["reviewer"]["model"] = reviewer_result.model[:128]
    report["reviewer"]["reported_input_tokens"] = reviewer_result.input_tokens
    report["reviewer"]["reported_output_tokens"] = reviewer_result.output_tokens
    report["reviewer"]["finished_at"] = utc_now()
    if args.save_content:
        report["reviewer"]["output"] = reviewer_result.text[:12_000]
        report["reviewer"]["output_truncated"] = len(reviewer_result.text) > 12_000
    report["status"] = "completed"
    report_store.update(report)

    print(f"ANÁLISE PRIMÁRIA ({primary_result.provider})\n{primary_result.text}")
    print(f"\nREVISÃO INDEPENDENTE ({reviewer_result.provider})\n{reviewer_result.text}")
    print(
        "\nUso registrado: "
        f"{primary_result.provider} entrada={primary_result.input_tokens} saída={primary_result.output_tokens}; "
        f"{reviewer_result.provider} entrada={reviewer_result.input_tokens} saída={reviewer_result.output_tokens}.",
        file=sys.stderr,
    )
    report_notice()
    return 0

def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "report":
        try:
            print(render_task_report(args.task_id, summary=args.summary))
            return 0
        except TaskReportError as exc:
            print(f"Erro no relatório: {exc}", file=sys.stderr)
            return 2

    if args.command == "budget":
        try:
            _print_budget_status(UsageBudget.from_environment())
            return 0
        except UsageBudgetError as exc:
            parser.exit(2, f"Erro no orçamento: {exc}\n")

    if args.command == "collab":
        return _run_collaboration(args, parser)

    if args.command == "collab-report":
        from .collab_reports import CollaborationReportError, render_collaboration_report

        try:
            print(render_collaboration_report(args.report_id, summary=args.summary))
            return 0
        except CollaborationReportError as exc:
            print(f"Erro no relatório de colaboração: {exc}", file=sys.stderr)
            return 2

    if args.command in {"ask", "plan"}:
        from .providers import GenerationRequest, ProviderError

        try:
            system_prompt = (
                PLANNER_SYSTEM_PROMPT
                if args.command == "plan"
                else args.system
            )
            request = GenerationRequest(
                system_prompt=system_prompt,
                user_prompt=" ".join(args.prompt),
                max_output_tokens=args.max_output_tokens,
            )
            budget = UsageBudget.from_environment()

            # This branch intentionally precedes provider construction: a dry-run
            # must work without provider credentials, feature flags, network or writes.
            if args.dry_run:
                preview = budget.preview(
                    args.provider,
                    request.system_prompt,
                    request.user_prompt,
                    request.max_output_tokens,
                )
                _print_dry_run(
                    preview,
                    enqueue_requested=(args.command == "plan" and args.enqueue),
                )
                return 0 if preview["allowed"] else 2

            provider = _provider_from_name(args.provider)
            reservation = budget.reserve(
                provider.name,
                request.system_prompt,
                request.user_prompt,
                request.max_output_tokens,
            )
            try:
                result = provider.generate(request)
            except ProviderError:
                budget.record_failure(reservation)
                raise
            _record_usage(budget, reservation, result)
            print(
                f"Uso registrado — {result.provider}: entrada "
                f"{result.input_tokens if result.input_tokens is not None else 'não informado'}, "
                f"saída {result.output_tokens if result.output_tokens is not None else 'não informado'} tokens. "
                "A reserva solicitada permanece contabilizada no limite.",
                file=sys.stderr,
            )

            if args.command == "ask":
                print(result.text)
                return 0

            plan = parse_task_plan(result.text)
            output = plan.to_dict()
            if args.enqueue:
                queue = _queue_from_environment()
                task = queue.add_task(
                    plan.title,
                    plan_description(plan),
                    plan_acceptance(plan),
                )
                output["queue_task_id"] = task["id"]
                output["queue_status"] = task["status"]
            print(json.dumps(output, ensure_ascii=False, indent=2))
            return 0
        except (ProviderError, TaskPlanValidationError, TaskQueueError, UsageBudgetError, ValueError) as exc:
            parser.exit(2, f"Erro no provedor/planejamento/orçamento: {exc}\n")

    queue = _queue_from_environment()
    try:
        if args.command == "status":
            tasks = queue.list_tasks()
            counts = Counter(task["status"] for task in tasks)
            print(f"Total: {len(tasks)}")
            for status in sorted(VALID_STATUSES):
                print(f"{status}: {counts[status]}")
            return 0

        if args.command == "list":
            tasks = queue.list_tasks(args.status)
            if not tasks:
                print("Nenhuma tarefa encontrada.")
                return 0
            for task in tasks:
                print(f"{task['id']} [{task['status']}] {task['title']}")
            return 0

        if args.command == "add":
            task = queue.add_task(args.title, args.description, args.acceptance)
            print(f"Tarefa adicionada: {task['id']} — {task['title']}")
            return 0

        if args.command == "next":
            task = queue.start_next()
            if task is None:
                print("Nenhuma tarefa pendente.")
            else:
                print(f"Tarefa ativa: {task['id']} — {task['title']}")
            return 0

        if args.command == "complete":
            task = queue.complete_task(args.task_id)
            print(f"Tarefa concluída: {task['id']} — {task['title']}")
            return 0

        if args.command == "block":
            task = queue.block_task(args.task_id, args.reason)
            print(f"Tarefa bloqueada: {task['id']} — {task['title']}")
            return 0

    except TaskQueueError as exc:
        parser.exit(2, f"Erro na fila: {exc}\n")

    parser.error("Comando não reconhecido.")
    return 2
