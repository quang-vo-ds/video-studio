from .base import BaseEmbedder


class EmbedderFactory:
    _registry: dict[str, type[BaseEmbedder]] = {}

    @classmethod
    def register(cls, name: str):
        def decorator(embedder_cls: type[BaseEmbedder]):
            cls._registry[name] = embedder_cls
            return embedder_cls
        return decorator

    @classmethod
    def create(cls, name: str, **kwargs) -> BaseEmbedder:
        if name not in cls._registry:
            raise ValueError(f"Unknown embedder: {name}. Available: {list(cls._registry.keys())}")
        return cls._registry[name](**kwargs)

