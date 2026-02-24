"""Nanobot - Personal AI assistant built on LangChain Deep Agents."""

import warnings

# Suppress noisy Pydantic serialization warnings from LangChain/LangGraph
# (Python 3.14 Pydantic v1 compatibility + message type serialization in checkpointing)
warnings.filterwarnings("ignore", message=".*Pydantic serializer warnings.*")
warnings.filterwarnings("ignore", message=".*PydanticSerializationUnexpectedValue.*")
warnings.filterwarnings("ignore", message=".*Core Pydantic V1.*")

__version__ = "0.1.0"
