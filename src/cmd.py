from conversation import save_conversation
from conversation import serialize_google_conversation
from conversation import serialize_openai_conversation
from conversation import serialize_anthropic_conversation
from config import get_commands, CMD
from config import get_tools_name
from config import get_skills_name
from config import BLUE, GREEN, RESET
from datetime import datetime
from system_prompt import SYSTEM_INSTRUCTION, REACT_SYSTEM_INSTRUCTION


def do_quit(conversation, conversation_uuid, react, provider, agent):

    # saving conversation locally
    if react is None or (
        provider != "google" and provider != "openai" and provider != "anthropic"
    ):
        timestamp = datetime.now().strftime("%Y-%m-%d")

        print("Entering do quit - Before saving conversation")
        if provider == "anthropic":
            serialized_conversation = serialize_anthropic_conversation(conversation)
            timestamp = datetime.now().strftime("%Y-%m-%d")
            save_conversation(
                agent, serialized_conversation, conversation_uuid, timestamp
            )

        elif provider == "google":
            serialized_google_conversation = serialize_google_conversation(conversation)
            timestamp = datetime.now().strftime("%Y-%m-%d")
            save_conversation(
                agent, serialized_google_conversation, conversation_uuid, timestamp
            )

        elif provider == "mistral":
            timestamp = datetime.now().strftime("%Y-%m-%d")
            save_conversation(agent, conversation, conversation_uuid, timestamp)

        elif provider == "openai":
            timestamp = datetime.now().strftime("%Y-%m-%d")
            save_conversation(agent, conversation, conversation_uuid, timestamp)

        elif provider == "openllm":
            timestamp = datetime.now().strftime("%Y-%m-%d")
            save_conversation(agent, conversation, conversation_uuid, timestamp)

    elif provider == "anthropic":  # when react is set
        serialized_conversation = serialize_anthropic_conversation(conversation)
        timestamp = datetime.now().strftime("%Y-%m-%d")
        save_conversation(agent, serialized_conversation, conversation_uuid, timestamp)

    elif provider == "google":
        serialized_google_conversation = serialize_google_conversation(conversation)
        timestamp = datetime.now().strftime("%Y-%m-%d")
        save_conversation(
            agent, serialized_google_conversation, conversation_uuid, timestamp
        )

    elif provider == "openai":
        timestamp = datetime.now().strftime("%Y-%m-%d")
        save_conversation(agent, conversation, conversation_uuid, timestamp)

    elif provider == "google":
        serialized_conversation = serialize_google_conversation(conversation)
        save_conversation(agent, serialized_conversation, conversation_uuid)

    elif provider == "openllm":
        serialized_conversation = serialize_google_conversation(conversation)
        save_conversation(agent, serialized_conversation, conversation_uuid)

    elif provider == "openai":
        serialized_conversation = serialize_openai_conversation(conversation)
        save_conversation(agent, serialized_conversation, conversation_uuid)

    print("Bye!")


def do_mcp(provider, mcp, mcp_managers):
    if provider != "dummy" and mcp == "yes":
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


def do_commands(
    user_prompt,
    conversation,
    conversation_uuid,
    react,
    provider,
    agent,
    provider_model,
    skills,
    tools_name,
    mcp,
    mcp_managers: list = None,
):

    if user_prompt == "/exit" or user_prompt == "/quit" or user_prompt == "/q":

        do_quit(conversation, conversation_uuid, react, provider, agent)
        # Conversation Loop exit condition
        return False

    # Agent id
    elif user_prompt == "/agent":
        print(f"agent name:{agent.name}, agent id:{agent.identity}")

    # Available cmd
    elif user_prompt == "/cmd":
        get_commands(CMD)

    # Conversation
    elif user_prompt == "/conversation":
        print(conversation)
        for message in conversation:
            if message.get("role") is not None:
                if message["role"] == "user":
                    print(f"{BLUE}{message}{RESET}")
                elif message["role"] == "assistant":
                    print(f"{GREEN}{message}{RESET}")
                elif message["role"] == "tool":  # for mistral/openllm
                    print(f"{GREEN}{message}{RESET}")
                elif message["role"] == "model":  # for google
                    print(f"{GREEN}{message}{RESET}")
            else:
                print(f"{GREEN}{message}{RESET}")

    # Conversation id
    elif user_prompt == "/conversation_id":
        print(f"{conversation_uuid}")

    # Last Context metadata
    elif user_prompt == "/context" and provider != "dummy":
        print(f"context usage info: {agent.LLMProvider.last_context_metadata}")

    # MCP server information
    elif user_prompt == "/mcp" and mcp == "yes" and provider != "dummy":
        do_mcp(provider, mcp, mcp_managers)

    # Model information
    elif user_prompt == "/model":
        print(f"{provider_model}")

    # Skills list
    elif user_prompt == "/skills" and provider != "dummy":
        get_skills_name(skills)

    # System Prompt
    elif user_prompt == "/system" and provider != "dummy":
        if react is None:
            print(SYSTEM_INSTRUCTION)
        else:
            print(REACT_SYSTEM_INSTRUCTION)

    # Tools list
    elif user_prompt == "/tools" and provider != "dummy":
        get_tools_name(tools_name)

    # Conversation keep going
    return True
