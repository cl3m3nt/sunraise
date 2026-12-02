import logging
from config import BLUE, RESET

# Logger config
logger = logging.getLogger(__name__)


def get_anthropic_usage_metadata(response):

    total_tokens = response.usage.input_tokens + response.usage.output_tokens

    print(f"{BLUE} anthropic response:{response}{RESET}")
    print(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    print(f"{BLUE} role:{response.role}{RESET}")
    print(f"{BLUE} model:{response.model}{RESET}")
    print(f"{BLUE} message_id:{response.id}{RESET}")
    print(f"{BLUE} input_token:s{response.usage.input_tokens}{RESET}")
    print(f"{BLUE} output_tokens:{response.usage.output_tokens}{RESET}")
    print(
        f"{BLUE} output_tokens_details, thinking_tokens:{response.usage.output_tokens_details.thinking_tokens}{RESET}"
    )
    print(f"{BLUE} total_tokens:{total_tokens}{RESET}")


def get_google_usage_metadata(response):

    # print(f"{BLUE} gemini response:{response}{RESET}")
    print(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    print(f"{BLUE} role:{response.candidates[0].content.role}{RESET}")
    print(f"{BLUE} model version:{response.model_version}{RESET}")
    print(f"{BLUE} response_id:{response.response_id}{RESET}")
    print(
        f"{BLUE} candidates_token_count:{response.usage_metadata.candidates_token_count}{RESET}"
    )
    print(
        f"{BLUE} prompt_token_count:{response.usage_metadata.prompt_token_count}{RESET}"
    )
    print(
        f"{BLUE} thoughts_token_count:{response.usage_metadata.thoughts_token_count}{RESET}"
    )
    print(
        f"{BLUE} total_token_count:{response.usage_metadata.total_token_count}{RESET}"
    )


def get_mistral_usage_metadata(response):

    total_tokens = response.usage.prompt_tokens + response.usage.completion_tokens

    print(f"{BLUE} mistral response:{response}{RESET}")
    print(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    print(f"{BLUE} role:{response.choices[0].message.role}{RESET}")
    print(f"{BLUE} model:{response.model}{RESET}")
    print(f"{BLUE} message_id:{response.id}{RESET}")
    print(f"{BLUE} prompt_tokens:{response.usage.prompt_tokens}{RESET}")
    print(f"{BLUE} completion_tokens:{response.usage.completion_tokens}{RESET}")
    print(
        f"{BLUE} completion_tokens_details, reasoning_tokens:{response.usage.completion_tokens_details["reasoning_tokens"]}{RESET}"
    )
    print(f"{BLUE} total_tokens:{total_tokens}{RESET}")


def get_openai_usage_metadata(response):

    role = "assistant"

    print(f"{BLUE} openai response:{response}{RESET}")
    print(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    print(f"{BLUE} role:{role}{RESET}")
    print(f"{BLUE} model:{response.model}{RESET}")
    print(f"{BLUE} id:{response.id}{RESET}")
    print(f"{BLUE} input_tokens:{response.usage.input_tokens}{RESET}")
    print(f"{BLUE} output_tokens:{response.usage.output_tokens}{RESET}")
    print(
        f"{BLUE} output_tokens_details, reasoning_tokens:{response.usage.output_tokens_details.reasoning_tokens}{RESET}"
    )
    print(f"{BLUE} total_tokens:{response.usage.total_tokens}{RESET}")


def get_openllm_usage_metadata(response):

    print(f"{BLUE} openllm response:{response}{RESET}")
    print(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    # print(f"{BLUE} role:{response.choices[0].message.role}{RESET}")
    print(f"{BLUE} model:{response.model}{RESET}")
    print(f"{BLUE} id:{response.id}{RESET}")
    print(f"{BLUE} prompt_tokens:{response.usage.prompt_tokens}{RESET}")
    print(f"{BLUE} completion_tokens:{response.usage.completion_tokens}{RESET}")
    print(
        f"{BLUE} completion_tokens_details, reasoning_tokens:{response.usage.completion_tokens_details.reasoning_tokens}{RESET}"
    )
    print(f"{BLUE} total_tokens:{response.usage.total_tokens}{RESET}")
