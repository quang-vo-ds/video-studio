import logging
from typing import Callable

from .base import BaseKeyframeExtractor

logger = logging.getLogger(__name__)


class KeyframeExtractorFactory:
    registry = {}

    @classmethod
    def register(cls, name: str) -> Callable:
        def inner_wrapper(
            wrapped_class: BaseKeyframeExtractor,
        ) -> BaseKeyframeExtractor:
            if name in cls.registry:
                logger.warning(f"Name {name} already exists. Will replace it")
            cls.registry[name] = wrapped_class
            return wrapped_class

        return inner_wrapper

    @classmethod
    def create(cls, name: str) -> Callable:
        if name not in cls.registry:
            raise ValueError(f"Name {name} does not exist in the registry")

        return cls.registry[name]
