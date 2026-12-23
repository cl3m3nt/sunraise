import argparse
import uuid
from dotenv import load_dotenv
import logging
from agent import Agent
from banner import get_banner

from rich.console import Console

from provider_anthropic import AnthropicProvider
from provider_dummy import DummyProvider
from provider_google import GoogleProvider
from provider_openai import OpenAIProvider
from provider_openllm import OpenLLMProvider
from provider_mistral import MistralProvider

from tools.weather import google_weather_tool
from tools.weather import openllm_weather_tool
from tools.weather import mistral_weather_tool
from tools.weather import openai_weather_tool
from tools.weather import anthropic_weather_tool
from tools.current_time import google_current_time_tool
from tools.current_time import openllm_current_time_tool
from tools.current_time import mistral_current_time_tool
from tools.current_time import openai_current_time_tool
from tools.current_time import anthropic_current_time_tool
from tools.read_skill import anthropic_read_skill_tool
from tools.read_skill import google_read_skill_tool
from tools.read_skill import openai_read_skill_tool
from tools.read_skill import openllm_read_skill_tool
from tools.read_skill import mistral_read_skill_tool

from system_prompt import SYSTEM_INSTRUCTION, REACT_SYSTEM_INSTRUCTION
from config import get_sunraise_version, get_provider_config_map
from config import build_anthropic_system_prompt
from config import build_google_config, build_google_react_config
from config import build_openai_system_prompt
from config import build_openllm_system_prompt
from config import build_mistral_system_prompt
from config import build_system_with_mcp
from config import YELLOW, GREEN, BLUE, RESET

from cmd import do_commands

from skills_loader import get_skills
from skills_loader import SKILLS_DIR


# saving load_dotenv() as boolean for downstream check
isdotenv = load_dotenv()

# Config map with all provider configurations
PROVIDER_CONFIG_MAP = get_provider_config_map()


# parse_arg helper function
def parse_args(argv: list | None = None) -> argparse.Namespace:
    # parsing arguments
    parser = argparse.ArgumentParser(description="Agent app")

    parser.add_argument(
        "--provider",
        type=str,
        help="provider name",
        choices=["anthropic", "dummy", "google", "openllm", "mistral", "openai"],
        default="dummy",
    )

    parser.add_argument(
        "--react",
        type=int,
        help="react iteration steps",
        choices=[3, 5, 7, 9, 100],
        default=None,
    )

    parser.add_argument(
        "--logging",
        help="logging level among WARNING, INFO, DEBUG",
        choices=["WARNING", "INFO", "DEBUG"],
        default="WARNING",
    )

    parser.add_argument(
        "--mcp",
        help="load local stdio mcp servers",
        choices=["yes", "no"],
        default="no",
    )

    return parser.parse_args(argv)


def debug_conversation(conversation):
    print("conversation from MAIN")
    for message in conversation:
        if message["role"] == "user":
            print(f"{BLUE}{message}{RESET}")
        elif message["role"] == "tool":
            print(f"{GREEN}{message}{RESET}")
        elif message["role"] == "assistant":
            print(f"{GREEN}{message}{RESET}")


# ---------------------------------------------------------------------------
# MAIN FUNCTION
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    # sunrAIse banner
    sunraise_version = get_sunraise_version()
    get_banner(sunraise_version)

    # gettings args parameter calling parse_args()
    args = parse_args()
    provider = args.provider
    react = args.react
    debug = args.logging
    mcp = args.mcp

    logging.basicConfig(
        level=(
            logging.DEBUG
            if args.logging == "DEBUG"
            else logging.INFO if args.logging == "INFO" else logging.WARNING
        ),
        format="[%(asctime)s] - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logger = logging.getLogger(__name__)

    # load config from map
    provider_cfg = PROVIDER_CONFIG_MAP[provider]

    provider_model = provider_cfg["model"]
    print(f"Model: {provider_model}\n")

    if mcp == "yes":

        # Creating and starting MCP server here after banner
        from mcp_config import (
            mcp_manager_greetings,
            mcp_manager_arithm,
            mcp_manager_calendar,
            mcp_managers,
            add_mcp_servers_tools_anthropic,
            add_mcp_servers_tools_google,
            add_mcp_servers_tools_openllm,
            add_mcp_servers_tools_mistral,
            add_mcp_servers_tools_openai,
        )

        # ------------------------------------
        # MCP SERVERS
        # ------------------------------------

        # Executing get_tools fom MCPManagers
        greetings_tools = mcp_manager_greetings.get_tools()
        arithm_tools = mcp_manager_arithm.get_tools()
        calendar_tools = mcp_manager_calendar.get_tools()
        mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

        # ------------------------------------
        # SYSTEM INSTRUCTION
        # ------------------------------------
        SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
        REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

        SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
            build_system_with_mcp(
                SYSTEM_INSTRUCTION_WITH_MCP,
                REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                mcp_servers_tools,
            )
        )

        SYSTEM_INSTRUCTION = SYSTEM_INSTRUCTION_WITH_MCP
        REACT_SYSTEM_INSTRUCTION = REACT_SYSTEM_INSTRUCTION_WITH_MCP

    if isdotenv:

        # ---------------------------------------------------------------------------
        # ANTHROPIC PROVIDER
        # ---------------------------------------------------------------------------
        if provider == "anthropic":

            # LOCAL TOOLS
            tools = [
                anthropic_weather_tool,
                anthropic_current_time_tool,
                anthropic_read_skill_tool,
            ]

            # MCP SERVERS TOOLS
            if mcp == "yes":
                add_mcp_servers_tools_anthropic(mcp_servers_tools, tools)

            # SKILLS
            skills = get_skills(SKILLS_DIR)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION}{RESET}")

                anthropic_config = build_anthropic_system_prompt(
                    REACT_SYSTEM_INSTRUCTION, skills
                )

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION}{RESET}")

                anthropic_config = build_anthropic_system_prompt(
                    SYSTEM_INSTRUCTION, skills
                )

            anthropic_llm = AnthropicProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
                None,
                anthropic_config,
                *tools,
            )
            a = Agent("anthropicAgent", anthropic_llm, "system")

        # ---------------------------------------------------------------------------
        # DUMMY PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "dummy":

            dummy_llm = DummyProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
            )
            a = Agent("dummyAgent", dummy_llm, "system")

        # ---------------------------------------------------------------------------
        # GOOGLE PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "google":

            # LOCAL TOOLS
            tools = [
                google_weather_tool,
                google_current_time_tool,
                google_read_skill_tool,
            ]
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            # MCP SERVERS TOOLS
            if mcp == "yes":
                add_mcp_servers_tools_google(mcp_servers_tools, tools)

            # SKILLS
            skills = get_skills(SKILLS_DIR)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            # ------------------------------------
            # GOOGLE SYSTEM INSTRUCTION
            # ------------------------------------

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION}{RESET}")

                google_config = build_google_react_config(
                    REACT_SYSTEM_INSTRUCTION, tools, skills
                )

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION}{RESET}")
                google_config = build_google_config(SYSTEM_INSTRUCTION, tools, skills)

            google_llm = GoogleProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
                None,
                google_config,
            )
            a = Agent("googleAgent", google_llm, "system")

        # ---------------------------------------------------------------------------
        # MISTRAL PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "mistral":

            tools = [
                mistral_weather_tool,
                mistral_current_time_tool,
                mistral_read_skill_tool,
            ]

            # MCP SERVERS TOOLS
            if mcp == "yes":
                add_mcp_servers_tools_mistral(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["function"]["name"])
            logger.info(tools_name)

            # ------------------------------------
            # MISTRAL SYSTEM INSTRUCTION
            # ------------------------------------

            if react is not None:
                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION}{RESET}")

                mistral_config = REACT_SYSTEM_INSTRUCTION

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION}{RESET}")

                mistral_config = SYSTEM_INSTRUCTION

            mistral_llm = MistralProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
                None,
                mistral_config,
                *tools,
            )
            a = Agent("mistralAgent", mistral_llm, "system")

        # ---------------------------------------------------------------------------
        # OPENLLM PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "openllm":

            # LOCAL TOOLS
            tools = [
                openllm_weather_tool,
                openllm_current_time_tool,
                openllm_read_skill_tool,
            ]

            # MCP SERVERS TOOLS
            if mcp == "yes":
                add_mcp_servers_tools_openllm(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["function"]["name"])
            logger.info(tools_name)

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION}{RESET}")

                openllm_config = REACT_SYSTEM_INSTRUCTION

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION}{RESET}")

                openllm_config = SYSTEM_INSTRUCTION

            openllm_llm = OpenLLMProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["base_url"],
                provider_cfg["temperature"],
                None,
                openllm_config,
                *tools,
            )
            a = Agent("openllmAgent", openllm_llm, "system")

        # ---------------------------------------------------------------------------
        # OPENAI PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "openai":

            # LOCAL TOOLS
            tools = [
                openai_weather_tool,
                openai_current_time_tool,
                openai_read_skill_tool,
            ]

            # MCP SERVERS TOOLS
            if mcp == "yes":
                add_mcp_servers_tools_openai(mcp_servers_tools, tools)

            # SKILLS
            skills = get_skills(SKILLS_DIR)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION}{RESET}")

                openai_config = build_openai_system_prompt(
                    REACT_SYSTEM_INSTRUCTION, skills
                )
            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION}{RESET}")

                openai_config = build_openai_system_prompt(SYSTEM_INSTRUCTION, skills)

            openai_llm = OpenAIProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
                None,
                openai_config,
                *tools,
            )

            a = Agent("openaiAgent", openai_llm, "system")

        logger.info("----------- CREATING Agent -----------")
        logger.info(
            f"Using {a.LLMProvider.provider} agent with {a.LLMProvider.model} LLM."
        )

        # ---------------------------------------------------------------------------
        # MAIN CONVERSATION LOOP
        # ---------------------------------------------------------------------------

        ACTIVE_CONVERSATION = True

        conversation_uuid = uuid.uuid4()

        conversation = []

        conversation_raw = []

        conversation_index = 0

        # System Instruction initial configuration for Mistral and OpenLLM
        if provider == "mistral":

            skills = get_skills(SKILLS_DIR)
            system_prompt = build_mistral_system_prompt(a.LLMProvider.config, skills)
            conversation.append(system_prompt)

        elif provider == "openllm":
            skills = get_skills(SKILLS_DIR)
            system_prompt = build_openllm_system_prompt(a.LLMProvider.config, skills)
            conversation.append(system_prompt)

        while ACTIVE_CONVERSATION:
            current_messages = []

            # ---------------------------------------------------------------------------
            # USER PROMPT MANAGEMENT
            # ---------------------------------------------------------------------------

            user_prompt = input("[user]:").strip()
            if user_prompt == "":
                continue

            if provider == "anthropic":
                user_message = {"role": "user", "content": user_prompt}
            elif provider == "dummy":
                user_message = user_prompt
            elif provider == "google":  # google has different message format with parts
                user_message = {"role": "user", "parts": [{"text": user_prompt}]}
            elif provider == "openllm":
                user_message = {"role": "user", "content": user_prompt}
            elif provider == "mistral":
                user_message = {"role": "user", "content": user_prompt}
            elif provider == "openai":
                user_message = {"role": "user", "content": user_prompt}

            # For all providers
            # store current user - agent messages
            current_messages.append(user_message)
            # store all user - agent messages into full conversation
            conversation.append(user_message)
            # store all user - agent messages into full conversation in raw format
            # conversation_raw.append(user_message)

            # Execute user prompt against available cli commands
            if user_prompt.startswith("/"):
                ACTIVE_CONVERSATION = do_commands(
                    user_prompt,
                    conversation,
                    conversation_uuid,
                    react,
                    provider,
                    a,
                    provider_model,
                    skills if provider != "dummy" else None,
                    tools_name if provider != "dummy" else None,
                    mcp,
                    mcp_managers if mcp == "yes" else None,
                )
                continue

            # conversation loop
            else:

                try:

                    # ---------------------------------------------------------------------------
                    # ANTHROPIC AGENT PROCESSING - DEFAULT AND REACT
                    # ---------------------------------------------------------------------------
                    if provider == "anthropic":
                        print(
                            f"{YELLOW}---- conversation step {conversation_index} ---{RESET}"
                        )
                        if not react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,  # response_with_tool.choices[0].message.content
                                        agent_response,  # response_with_tool
                                        json_initial_response,  # or prepared_input_with_tools
                                        agent_prepared_tools_result,  # tool_results
                                    ) = a(conversation, mcp_managers)
                                else:
                                    (
                                        agent_response_txt,  # response_with_tool.choices[0].message.content
                                        agent_response,  # response_with_tool
                                        json_initial_response,  # or prepared_input_with_tools
                                        agent_prepared_tools_result,  # tool_results
                                    ) = a(conversation, None)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    agent_response_txt, agent_response, conversation = (
                                        a.react_call(conversation, mcp_managers, react)
                                    )
                                else:
                                    agent_response_txt, agent_response, conversation = (
                                        a.react_call(conversation, None, react)
                                    )

                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response_txt,
                        }

                    # ---------------------------------------------------------------------------
                    # GOOGLE AGENT PROCESSING - DEFAULT AND REACT
                    # ---------------------------------------------------------------------------

                    elif provider == "google":

                        print(
                            f"{YELLOW}---- conversation step {conversation_index} ---{RESET}"
                        )

                        if not react:
                            # OPTION 1: ADDING MCP MANAGER here as an agent call ARG

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, mcp_managers)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, None)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, mcp_managers, react)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, None, react)

                            console.print("[green]✓ Agent response received![/green]")

                        # google has different message format with parts
                        agent_message = {
                            "role": "model",
                            "parts": [{"text": agent_response_txt}],
                        }

                    # ---------------------------------------------------------------------------
                    # MISTRAL AGENT PROCESSING - DEFAULT AND REACT
                    # ---------------------------------------------------------------------------

                    elif provider == "mistral":

                        print(
                            f"{YELLOW}---- conversation step {conversation_index} ---{RESET}"
                        )

                        if not react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):

                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, mcp_managers)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, None)

                            console.print("[green]✓ Agent response received![/green]")

                            agent_message = {
                                "role": "assistant",
                                "content": agent_response_txt,
                            }

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):

                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, mcp_managers, react)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, None, react)

                            console.print("[green]✓ Agent response received![/green]")

                            agent_message = {
                                "role": "assistant",
                                "content": agent_response_txt,
                            }

                    # ---------------------------------------------------------------------------
                    # OPENAI AGENT PROCESSING - DEFAULT AND REACT
                    # ---------------------------------------------------------------------------

                    elif provider == "openai":
                        print(
                            f"{YELLOW}---- conversation step {conversation_index} ---{RESET}"
                        )
                        if not react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,  # response_with_tool.choices[0].message.content
                                        agent_response,  # response_with_tool
                                        json_initial_response,  # or prepared_input_with_tools
                                        agent_prepared_tools_result,  # tool_results
                                    ) = a(conversation, mcp_managers)
                                else:
                                    (
                                        agent_response_txt,  # response_with_tool.choices[0].message.content
                                        agent_response,  # response_with_tool
                                        json_initial_response,  # or prepared_input_with_tools
                                        agent_prepared_tools_result,  # tool_results
                                    ) = a(conversation, None)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, mcp_managers, react)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, None, react)

                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response_txt,
                        }

                    # ---------------------------------------------------------------------------
                    # OPENLLM AGENT PROCESSING - DEFAULT AND REACT
                    # ---------------------------------------------------------------------------

                    elif provider == "openllm":

                        print(
                            f"{YELLOW}---- conversation step {conversation_index} ---{RESET}"
                        )
                        if not react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, mcp_managers)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        json_initial_response,
                                        agent_prepared_tools_result,
                                    ) = a(conversation, None)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                if mcp == "yes":
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, mcp_managers, react)
                                else:
                                    (
                                        agent_response_txt,
                                        agent_response,
                                        conversation,
                                    ) = a.react_call(conversation, None, react)

                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response_txt,
                        }

                    # ---------------------------------------------------------------------------
                    # DUMMY AGENT PROCESSING - DEFAULT
                    # ---------------------------------------------------------------------------

                    elif provider == "dummy":
                        agent_message = a(user_prompt)
                        agent_response = a(user_prompt)

                    # ---------------------------------------------------------------------------
                    # AGENT RESPONSE PRINT
                    # ---------------------------------------------------------------------------

                    print(f"[agent]:{agent_response_txt}")

                    # appending agent_message to user-agent one turn messages
                    current_messages.append(agent_message)

                    # ---------------------------------------------------------------------------
                    # CONVERSATION AND GLOBAL TURN MANAGEMENT
                    # ---------------------------------------------------------------------------

                    # appending agent_message to full conversation

                    if react is None:
                        if (
                            agent_prepared_tools_result is not None
                            and provider != "openai"
                        ):
                            # add for every provider tool call
                            conversation.append(json_initial_response)

                            if provider == "anthropic":
                                conversation.append(agent_prepared_tools_result)

                            elif provider == "mistral":
                                # conversation.append(agent_prepared_tools_result)
                                # iterating over tool_results to append to conversation
                                for result in agent_prepared_tools_result:
                                    conversation.append(result)

                            elif provider == "openllm":
                                # conversation.append(agent_prepared_tools_result)
                                # iterating over tool_results to append to conversation
                                for result in agent_prepared_tools_result:
                                    conversation.append(result)

                            elif provider == "google":
                                conversation.append(agent_prepared_tools_result)

                        elif (
                            agent_prepared_tools_result is not None
                            and provider == "openai"
                        ):
                            for tool_call in json_initial_response:
                                conversation.append(tool_call)
                            for result in agent_prepared_tools_result:
                                conversation.append(result)

                        # adding agent message for all providers
                        conversation.append(agent_message)

                    elif react:
                        # adding agent message for all providers
                        conversation.append(agent_message)

                    conversation_index = conversation_index + 1

                # ---------------------------------------------------------------------------
                # CONVERSATION AND GLOBAL TURN MANAGEMENT
                # ---------------------------------------------------------------------------

                except Exception as e:
                    print(
                        "There was an error while calling LLM API. Safe exit. More info:"
                    )
                    print(e)
                    active_conversation = False

    # ---------------------------------------------------------------------------
    # CONVERSATION FOR DUMMY
    # ---------------------------------------------------------------------------

    else:
        if provider == "dummy":

            dummy_llm = DummyProvider(
                provider_cfg["name"],
                provider_cfg["model"],
                provider_cfg["api_key"],
                provider_cfg["temperature"],
            )
            a = Agent("dummyAgent", dummy_llm, "system")

            active_conversation = True

            while active_conversation:
                user_prompt = input("[user]:")

                if (
                    user_prompt == "exit"
                    or user_prompt == "quit"
                    or user_prompt == "/q"
                ):
                    active_conversation = False
                    print("Bye!")

                else:
                    print("ici")
                    agent_response = a(user_prompt)
                    print(f"[agent]:{agent_response}")

        else:
            print("There is no .env file and provider is not dummy model. Safe exit.")
