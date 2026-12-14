from abc import ABC, abstractmethod


class LLMProvider(ABC):

    def __init__(self, name, model, api_key, temperature, last_context_metadata=None):
        self.name = name
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.last_context_metadata = last_context_metadata

    @abstractmethod
    def __call__(
        self, message, mcp_managers: list | None
    ):  # adding mcp_manager parameter
        pass

    @abstractmethod
    def extract_text(self, conversation, test):
        pass

    @abstractmethod
    def extract_function_calls(self, conversation):
        pass

    @abstractmethod
    def react_call(self, conversation, max_steps):
        pass
