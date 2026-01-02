import logging
from typing import Callable

from .base import BaseObjectTracker

logger = logging.getLogger(__name__)


class ObjectTrackerFactory:
    registry = {}

    @classmethod
    def register(cls, name: str) -> Callable:
        def inner_wrapper(
            wrapped_class: BaseObjectTracker,
        ) -> BaseObjectTracker:
            if name in cls.registry:
                logger.warning(f"Name {name} already exists. Will replace it")
            cls.registry[name] = wrapped_class
            return wrapped_class

        return inner_wrapper

    @classmethod
    def create(cls, name: str) -> type[BaseObjectTracker]:
        if name not in cls.registry:
            raise ValueError(
                f"Unknown tracker: {name}. "
                f"Available: {list(cls.registry.keys())}"
            )
        return cls.registry[name]

