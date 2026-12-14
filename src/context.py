import logging
from config import BLUE, RESET

# Logger config
logger = logging.getLogger(__name__)


def get_anthropic_usage_metadata(response):

    total_tokens = response.usage.input_tokens + response.usage.output_tokens

    # logger.info(f"{BLUE} anthropic response:{response}{RESET}")
    logger.info(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    logger.info(f"{BLUE} role:{response.role}{RESET}")
    logger.info(f"{BLUE} model:{response.model}{RESET}")
    logger.info(f"{BLUE} message_id:{response.id}{RESET}")
    logger.info(f"{BLUE} input_tokens:{response.usage.input_tokens}{RESET}")
    logger.info(f"{BLUE} output_tokens:{response.usage.output_tokens}{RESET}")
    logger.info(
        f"{BLUE} output_tokens_details, thinking_tokens:{response.usage.output_tokens_details.thinking_tokens}{RESET}"
    )
    logger.info(f"{BLUE} total_tokens:{total_tokens}{RESET}")

    last_context_metadata = {
        "role": response.role,
        "model": response.model,
        "message_id": response.id,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "output_tokens_details, thinking_tokens": response.usage.output_tokens_details.thinking_tokens,
        "total_tokens": total_tokens,
    }
    return last_context_metadata


def get_google_usage_metadata(response):

    # logger.info(f"{BLUE} gemini response:{response}{RESET}")
    logger.info(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    logger.info(f"{BLUE} role:{response.candidates[0].content.role}{RESET}")
    logger.info(f"{BLUE} model version:{response.model_version}{RESET}")
    logger.info(f"{BLUE} response_id:{response.response_id}{RESET}")
    logger.info(
        f"{BLUE} candidates_token_count:{response.usage_metadata.candidates_token_count}{RESET}"
    )
    logger.info(
        f"{BLUE} prompt_token_count:{response.usage_metadata.prompt_token_count}{RESET}"
    )
    logger.info(
        f"{BLUE} thoughts_token_count:{response.usage_metadata.thoughts_token_count}{RESET}"
    )
    logger.info(
        f"{BLUE} total_token_count:{response.usage_metadata.total_token_count}{RESET}"
    )

    last_context_metadata = {
        "role": response.candidates[0].content.role,
        "model": response.model_version,
        "response_id": response.response_id,
        "candidates_token_count": response.usage_metadata.candidates_token_count,
        "prompt_token_count": response.usage_metadata.prompt_token_count,
        "thoughts_token_count": response.usage_metadata.thoughts_token_count,
        "total_token_count": response.usage_metadata.total_token_count,
    }
    return last_context_metadata


def get_mistral_usage_metadata(response):

    total_tokens = response.usage.prompt_tokens + response.usage.completion_tokens

    logger.info(f"{BLUE} mistral response:{response}{RESET}")
    logger.info(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    logger.info(f"{BLUE} role:{response.choices[0].message.role}{RESET}")
    logger.info(f"{BLUE} model:{response.model}{RESET}")
    logger.info(f"{BLUE} response_id:{response.id}{RESET}")
    logger.info(f"{BLUE} prompt_tokens:{response.usage.prompt_tokens}{RESET}")
    logger.info(f"{BLUE} completion_tokens:{response.usage.completion_tokens}{RESET}")
    logger.info(
        f"{BLUE} completion_tokens_details, reasoning_tokens:{response.usage.completion_tokens_details["reasoning_tokens"]}{RESET}"
    )
    logger.info(f"{BLUE} total_tokens:{total_tokens}{RESET}")

    last_context_metadata = {
        "role": response.choices[0].message.role,
        "model": response.model,
        "response_id": response.id,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "completion_tokens_details, reasoning_tokens": response.usage.completion_tokens_details[
            "reasoning_tokens"
        ],
        "total_tokens": total_tokens,
    }
    return last_context_metadata


def get_openai_usage_metadata(response):

    role = "assistant"

    # logger.info(f"{BLUE} openai response:{response}{RESET}")
    logger.info(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    logger.info(f"{BLUE} role:{role}{RESET}")
    logger.info(f"{BLUE} model:{response.model}{RESET}")
    logger.info(f"{BLUE} id:{response.id}{RESET}")
    logger.info(f"{BLUE} input_tokens:{response.usage.input_tokens}{RESET}")
    logger.info(f"{BLUE} output_tokens:{response.usage.output_tokens}{RESET}")
    logger.info(
        f"{BLUE} output_tokens_details, reasoning_tokens:{response.usage.output_tokens_details.reasoning_tokens}{RESET}"
    )
    logger.info(f"{BLUE} total_tokens:{response.usage.total_tokens}{RESET}")

    last_context_metadata = {
        "role": role,
        "model": response.model,
        "response_id": response.id,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "output_tokens_details, reasoning_tokens": response.usage.output_tokens_details.reasoning_tokens,
        "total_tokens": response.usage.total_tokens,
    }
    return last_context_metadata


def get_openllm_usage_metadata(response):

    # logger.info(f"{BLUE} openllm response:{response}{RESET}")
    logger.info(f"{BLUE}--------- context usage metatadata info ---------{RESET}")
    # logger.info(f"{BLUE} role:{response.choices[0].message.role}{RESET}")
    logger.info(f"{BLUE} model:{response.model}{RESET}")
    logger.info(f"{BLUE} response id:{response.id}{RESET}")
    logger.info(f"{BLUE} prompt_tokens:{response.usage.prompt_tokens}{RESET}")
    logger.info(f"{BLUE} completion_tokens:{response.usage.completion_tokens}{RESET}")
    logger.info(
        f"{BLUE} completion_tokens_details, reasoning_tokens:{response.usage.completion_tokens_details.reasoning_tokens}{RESET}"
    )
    logger.info(f"{BLUE} total_tokens:{response.usage.total_tokens}{RESET}")

    last_context_metadata = {
        # "role":role,
        "model": response.model,
        "response_id": response.id,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "completion_tokens_details, reasoning_tokens": response.usage.completion_tokens_details.reasoning_tokens,
        "total_tokens": response.usage.total_tokens,
    }
    return last_context_metadata
