"""Command-line interface for the Agente Muso task queue and AI providers."""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

from .providers import (
    GeminiProvider,
    GenerationRequest,
    GroqProvider,
    ProviderError,
)
from .queue import TaskQueue, TaskQueueError, VALID_STATUSES


def _queue_from_environment() -> TaskQueue:
    path = Path(os.getenv("MUSO_QUEUE_FILE", "data/queue.json"))
    return TaskQueue(path)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="muso",
        description="Central de tarefas do Agente Muso (sem API externa por padrão).",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("status", help="Mostra o resumo da fila.")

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

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "ask":
        try:
            provider = (
                GeminiProvider.from_environment()
                if args.provider == "gemini"
                else GroqProvider.from_environment()
            )
            result = provider.generate(
                GenerationRequest(
                    system_prompt=args.system,
                    user_prompt=" ".join(args.prompt),
                    max_output_tokens=args.max_output_tokens,
                )
            )
            print(result.text)
            return 0
        except (ProviderError, ValueError) as exc:
            parser.exit(2, f"Erro no provedor de IA: {exc}\n")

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
