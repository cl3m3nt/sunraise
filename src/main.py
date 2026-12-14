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
from config import YELLOW, GREEN, RESET
from config import get_commands, CMD
from config import get_tools_name
from config import get_skills_name

from skills_loader import get_skills
from skills_loader import SKILLS_DIR

from conversation import save_conversation
from conversation import serialize_google_conversation
from conversation import serialize_openai_conversation
from conversation import serialize_anthropic_conversation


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

    return parser.parse_args(argv)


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

    if isdotenv:

        # ---------------------------------------------------------------------------
        # ANTHROPIC PROVIDER
        # ---------------------------------------------------------------------------
        if provider == "anthropic":

            tools = [
                anthropic_weather_tool,
                anthropic_current_time_tool,
                anthropic_read_skill_tool,
            ]

            skills = get_skills(SKILLS_DIR)

            # ------------------------------------
            # MCP SUBSECTION
            # ------------------------------------

            # Executing get_tools fom MCPManagers
            greetings_tools = mcp_manager_greetings.get_tools()
            arithm_tools = mcp_manager_arithm.get_tools()
            calendar_tools = mcp_manager_calendar.get_tools()

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            add_mcp_servers_tools_anthropic(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
            REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

            SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
                build_system_with_mcp(
                    SYSTEM_INSTRUCTION_WITH_MCP,
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                    mcp_servers_tools,
                )
            )

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                anthropic_config = build_anthropic_system_prompt(
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP, skills
                )

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                anthropic_config = build_anthropic_system_prompt(
                    SYSTEM_INSTRUCTION_WITH_MCP, skills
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

            # ------------------------------------
            # TOOLS SUBSECTION
            # ------------------------------------

            tools = [
                google_weather_tool,
                google_current_time_tool,
                google_read_skill_tool,
            ]
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            # ------------------------------------
            # SKILLS SUBSECTION
            # ------------------------------------
            skills = get_skills(SKILLS_DIR)

            # ------------------------------------
            # MCP SUBSECTION
            # ------------------------------------
            greetings_tools = mcp_manager_greetings.get_tools()
            arithm_tools = mcp_manager_arithm.get_tools()
            calendar_tools = mcp_manager_calendar.get_tools()

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            add_mcp_servers_tools_google(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
            REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

            SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
                build_system_with_mcp(
                    SYSTEM_INSTRUCTION_WITH_MCP,
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                    mcp_servers_tools,
                )
            )

            # ------------------------------------
            # GOOGLE SYSTEM INSTRUCTION
            # ------------------------------------

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                google_config = build_google_react_config(
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP, tools, skills
                )

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")
                google_config = build_google_config(
                    SYSTEM_INSTRUCTION_WITH_MCP, tools, skills
                )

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
        # OPENLLM PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "openllm":

            # system instruction + tool config passed during LLM creation
            tools = [
                openllm_weather_tool,
                openllm_current_time_tool,
                openllm_read_skill_tool,
            ]

            # ------------------------------------
            # MCP SUBSECTION
            # ------------------------------------
            greetings_tools = mcp_manager_greetings.get_tools()
            arithm_tools = mcp_manager_arithm.get_tools()
            calendar_tools = mcp_manager_calendar.get_tools()

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            add_mcp_servers_tools_openllm(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["function"]["name"])
            logger.info(tools_name)

            SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
            REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

            SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
                build_system_with_mcp(
                    SYSTEM_INSTRUCTION_WITH_MCP,
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                    mcp_servers_tools,
                )
            )

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                openllm_config = REACT_SYSTEM_INSTRUCTION_WITH_MCP

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                openllm_config = SYSTEM_INSTRUCTION_WITH_MCP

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
        # MISTRAL PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "mistral":

            tools = [
                mistral_weather_tool,
                mistral_current_time_tool,
                mistral_read_skill_tool,
            ]

            # ------------------------------------
            # MCP SUBSECTION
            # ------------------------------------
            # Executing get_tools fom MCPManagers
            greetings_tools = mcp_manager_greetings.get_tools()
            arithm_tools = mcp_manager_arithm.get_tools()
            calendar_tools = mcp_manager_calendar.get_tools()

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            add_mcp_servers_tools_mistral(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["function"]["name"])
            logger.info(tools_name)

            SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
            REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

            SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
                build_system_with_mcp(
                    SYSTEM_INSTRUCTION_WITH_MCP,
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                    mcp_servers_tools,
                )
            )

            # ------------------------------------
            # MISTRAL SYSTEM INSTRUCTION
            # ------------------------------------

            if react is not None:
                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                mistral_config = REACT_SYSTEM_INSTRUCTION_WITH_MCP

            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                mistral_config = SYSTEM_INSTRUCTION_WITH_MCP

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
        # OPENAI PROVIDER
        # ---------------------------------------------------------------------------
        elif provider == "openai":

            tools = [
                openai_weather_tool,
                openai_current_time_tool,
                openai_read_skill_tool,
            ]

            skills = get_skills(SKILLS_DIR)

            # ------------------------------------
            # MCP SUBSECTION
            # ------------------------------------
            greetings_tools = mcp_manager_greetings.get_tools()
            arithm_tools = mcp_manager_arithm.get_tools()
            calendar_tools = mcp_manager_calendar.get_tools()

            mcp_servers_tools = [greetings_tools, arithm_tools, calendar_tools]

            add_mcp_servers_tools_openai(mcp_servers_tools, tools)

            logger.info("----------- LISTING local + mcp Tools -----------")
            tools_name = []
            for t in tools:
                tools_name.append(t["name"])
            logger.info(tools_name)

            SYSTEM_INSTRUCTION_WITH_MCP = SYSTEM_INSTRUCTION
            REACT_SYSTEM_INSTRUCTION_WITH_MCP = REACT_SYSTEM_INSTRUCTION

            SYSTEM_INSTRUCTION_WITH_MCP, REACT_SYSTEM_INSTRUCTION_WITH_MCP = (
                build_system_with_mcp(
                    SYSTEM_INSTRUCTION_WITH_MCP,
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP,
                    mcp_servers_tools,
                )
            )

            if react is not None:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{REACT_SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                openai_config = build_openai_system_prompt(
                    REACT_SYSTEM_INSTRUCTION_WITH_MCP, skills
                )
            else:

                logger.info(
                    "----------- BUILDING System instruction with MCP -----------"
                )
                logger.info("\n" + f"{GREEN}{SYSTEM_INSTRUCTION_WITH_MCP}{RESET}")

                openai_config = build_openai_system_prompt(
                    SYSTEM_INSTRUCTION_WITH_MCP, skills
                )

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

        active_conversation = True

        conversation_uuid = uuid.uuid4()

        conversation = []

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

        while active_conversation:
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
            elif provider == "google":
                user_message = {"role": "user", "parts": [{"text": user_prompt}]}
            elif provider == "openllm":
                user_message = {"role": "user", "content": user_prompt}
            elif provider == "mistral":
                user_message = {"role": "user", "content": user_prompt}
            elif provider == "openai":
                user_message = {"role": "user", "content": user_prompt}

            # For all provider
            # store current user - agent messages
            current_messages.append(user_message)
            # store all user - agent messages into full conversation
            conversation.append(user_message)

            # conversation exit condition
            if user_prompt == "/exit" or user_prompt == "/quit" or user_prompt == "/q":
                active_conversation = False

                # saving conversation locally
                if react is None or (
                    provider != "google"
                    and provider != "openai"
                    and provider != "anthropic"
                ):
                    save_conversation(a, conversation, conversation_uuid)
                elif provider == "anthropic":
                    serialized_conversation = serialize_anthropic_conversation(
                        conversation
                    )
                    conversation_path = save_conversation(
                        a, serialized_conversation, conversation_uuid
                    )
                elif provider == "google":
                    serialized_conversation = serialize_google_conversation(
                        conversation
                    )
                    conversation_path = save_conversation(
                        a, serialized_conversation, conversation_uuid
                    )
                elif provider == "openllm":
                    serialized_conversation = serialize_google_conversation(
                        conversation
                    )
                    conversation_path = save_conversation(
                        a, serialized_conversation, conversation_uuid
                    )
                elif provider == "openai":
                    serialized_conversation = serialize_openai_conversation(
                        conversation
                    )
                    conversation_path = save_conversation(
                        a, serialized_conversation, conversation_uuid
                    )

                print("Bye!")

            # Agent id
            elif user_prompt == "/agent":
                print(f"agent name:{a.name}, agent id:{a.identity}")

            # Available cmd
            elif user_prompt == "/cmd":
                get_commands(CMD)

            # Conversation id
            elif user_prompt == "/conversation":
                print(f"{conversation_uuid}")

            # Last Context metadata
            elif user_prompt == "/context":
                print(f"context usage info: {a.LLMProvider.last_context_metadata}")

            # MCP server information
            elif user_prompt == "/mcp":
                if provider != "dummy":
                    print(f"MCP servers: {', '.join(mcp_managers)}")
                    for mcp_manager in mcp_managers.values():
                        print(
                            f"MCP server: {mcp_manager.name}, "
                            f"status: {mcp_manager.mcp_client.server_status}"
                        )
                        for t in mcp_manager.mcp_client.tools:
                            print(f"tool:{t["name"]}, {t["description"]}")
                else:
                    print("No MCP server available")

            # Model information
            elif user_prompt == "/model":
                print(f"{provider_model}")

            # Skills list
            elif user_prompt == "/skills":
                get_skills_name(skills)

            # Tools list
            elif user_prompt == "/tools":
                get_tools_name(tools_name)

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

                                agent_response = a(conversation, mcp_managers)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                agent_response = a.react_call(
                                    conversation, mcp_managers, react
                                )
                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response,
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

                                agent_response = a(conversation, mcp_managers)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                agent_response = a.react_call(
                                    conversation, mcp_managers, react
                                )
                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "model",
                            "parts": [{"text": agent_response}],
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

                                agent_response = a(conversation, mcp_managers)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                agent_response = a.react_call(
                                    conversation, mcp_managers, react
                                )
                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response,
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

                                agent_response = a(conversation, mcp_managers)

                            console.print("[green]✓ Agent response received![/green]")

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                agent_response = a.react_call(
                                    conversation, mcp_managers, react
                                )
                            console.print("[green]✓ Agent response received![/green]")

                        agent_message = {
                            "role": "assistant",
                            "content": agent_response,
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

                                agent_response = a(conversation, mcp_managers)

                            console.print("[green]✓ Agent response received![/green]")

                            agent_message = {
                                "role": "assistant",
                                "content": agent_response,
                            }

                        elif react:

                            console = Console()
                            with console.status(
                                "[yellow]Shining for agent response...[/yellow]",
                                spinner="dots",
                                spinner_style="yellow",
                            ):
                                agent_response = a.react_call(
                                    conversation, mcp_managers, react
                                )
                            console.print("[green]✓ Agent response received![/green]")

                            agent_message = {
                                "role": "assistant",
                                "content": agent_response,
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

                    print(f"[agent]:{agent_response}")

                    # appending agent_message to user-agent one turn messages
                    current_messages.append(agent_message)

                    # ---------------------------------------------------------------------------
                    # CONVERSATION AND GLOBAL TURN MANAGEMENT
                    # ---------------------------------------------------------------------------

                    # appending agent_message to full conversation
                    if provider != "google" or react is None:
                        conversation.append(agent_message)

                    # print("---- current conversation ----")
                    # print(conversation)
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
                    agent_response = a(user_prompt)
                    print(f"[agent]:{agent_response}")

        else:
            print("There is no .env file and provider is not dummy model. Safe exit.")
