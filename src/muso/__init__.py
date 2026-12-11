"""Agente Muso: a dependency-free core package."""

from .queue import TaskQueue, TaskQueueError

__all__ = ["TaskQueue", "TaskQueueError"]
