import logging
from config import BLUE, RESET

# Logger config
logger = logging.getLogger(__name__)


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
