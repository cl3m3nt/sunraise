import anthropic
from llm import LLMProvider
import json
import logging
from config import TOOL_SWITCH
from config import BLUE, GREEN, RESET
from context import get_anthropic_usage_metadata

logger = logging.getLogger(__name__)


class AnthropicProvider(LLMProvider):
    provider = "anthropic"

    def __init__(
        self, name, model, api_key, temperature, last_context_metadata, config, *args
    ):
        super().__init__(name, model, api_key, temperature, last_context_metadata)
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.config = config
        self.args = args

    def __call__(self, conversation, mcp_managers: dict | None):

        # defining tool from self.args
        tools = list(self.args)

        self.debug_conversation(conversation)

        # print(f"{BLUE}input conversation{RESET}")
        # print(conversation)

        # initial response
        response = self.client.messages.create(
            model=self.model,
            system=self.config,
            max_tokens=1000,
            # max_tokens=16000, # enough for thinking + response
            # output_config={"effort": "low"}, # low effort thinking
            # cache_control={"type": "ephemeral"}, # cache system + tool + history
            messages=conversation,
            tools=tools,
        )

        # works with both text pure text or list of block
        prepared_json_initial_response = {
            "role": "assistant",
            "content": response.content,
        }

        # print(f"{BLUE}initial response json prepared{RESET}")
        # print(prepared_json_initial_response)

        self.last_context_metadata = get_anthropic_usage_metadata(response)

        # tool_calls built from block
        tool_calls = [block for block in response.content if block.type == "tool_use"]

        if tool_calls:
            prepared_input_with_tools = []
            prepared_input_with_tools.append(
                {"role": "assistant", "content": response.content}
            )

            # tool_result definition
            tool_results = []

            for tool_call in tool_calls:
                logger.info(f"TOOL CALL:{tool_call.name} {tool_call.input}")

                if tool_call.name in TOOL_SWITCH:
                    tool_function = TOOL_SWITCH[tool_call.name]
                    logger.info(f"{BLUE}tool_function:{tool_function}{RESET}")
                    tool_function_args = tool_call.input
                    result = tool_function(**tool_function_args)

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------

                elif (
                    tool_call.name == "greetings" or tool_call.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool
                    tool_function_args = tool_call.input

                    if tool_call.name == "greetings":
                        result = tool_function("greetings", tool_function_args)
                    elif tool_call.name == "farewell":
                        result = tool_function("farewell", tool_function_args)

                    logger.info(f"{BLUE} greeting/farewell result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                # ------------------------------------

                elif (
                    tool_call.name == "add" or tool_call.name == "multiply"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["arithm"].execute_tool
                    tool_function_args = tool_call.input

                    if tool_call.name == "add":
                        result = tool_function("add", tool_function_args)
                    elif tool_call.name == "multiply":
                        result = tool_function("multiply", tool_function_args)

                    logger.info(f"{BLUE} add/multiply result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                # ------------------------------------
                elif (
                    tool_call.name == "get_calendar_events"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["calendar"].execute_tool
                    tool_function_args = tool_call.input

                    if tool_call.name == "get_calendar_events":
                        result = tool_function(
                            "get_calendar_events", tool_function_args
                        )

                    logger.info(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{tool_call.name}'"

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )

            # all tool_result concatenated as prepared_tool_result
            prepared_tool_result = {"role": "user", "content": tool_results}

            # initial response + prepared_tool_result
            prepared_input_with_tools.append(prepared_tool_result)

            # print(f"{BLUE}prepared input tools results{RESET}")
            # print(prepared_input_with_tools)

            # conversation + prepared input with tools
            # print(f"{BLUE}conversation + prepared input with tools{RESET}")
            # print(conversation + prepared_input_with_tools)

            # final response
            response_with_tool = self.client.messages.create(
                model=self.model,
                system=self.config,
                max_tokens=1000,
                messages=conversation + prepared_input_with_tools,
                tools=tools,
            )

            # print(f"{BLUE}response with tools{RESET}")
            # print(response_with_tool)

            self.last_context_metadata = get_anthropic_usage_metadata(response)

            return (
                response_with_tool.content[0].text,
                response_with_tool,
                prepared_json_initial_response,
                prepared_tool_result,
            )

        else:

            return (
                response.content[0].text,
                response,
                prepared_json_initial_response,
                None,
            )

    def extract_text(self, model_turn) -> str:
        """Extract text content from an Anthropic message."""
        texts = [
            block.text for block in model_turn.content if getattr(block, "text", None)
        ]
        return "\n".join(texts).strip()

    def extract_function_calls(self, model_turn):
        """Extract the tool_call of the LLM (Actions)"""
        tool_calls = [block for block in model_turn.content if block.type == "tool_use"]
        return tool_calls

    def react_call(self, conversation, mcp_managers: dict | None, max_steps):

        # defining tool from self.args
        tools = list(self.args)

        self.debug_conversation(conversation)

        for step in range(1, max_steps + 1):

            # Initial response from model
            response = self.client.messages.create(
                model=self.model,
                system=self.config,
                max_tokens=1000,
                # max_tokens=16000, # enough for thinking + response
                # output_config={"effort": "low"}, # low effort thinking
                # cache_control={"type": "ephemeral"}, # cache system + tool + history
                messages=conversation,
                tools=tools,
            )

            self.last_context_metadata = get_anthropic_usage_metadata(response)

            # Defining model turn
            model_turn = response
            print(f"{BLUE}--- react turn {step} ---{RESET}")

            # Extract Text
            thought = self.extract_text(model_turn)

            # Extract Tool calls
            tool_calls = self.extract_function_calls(model_turn)

            if thought:
                print(f"    [thought {step}]: {thought}")

            # Exiting ReAct loop
            if not tool_calls:
                # self.debug_conversation(conversation)
                return thought, response, conversation

            # Preparing input with tool calls
            if tool_calls:
                conversation.append({"role": "assistant", "content": response.content})

            # Actions
            tool_results = []
            for tool_call in tool_calls:
                tool_function_args = tool_call.input
                print(f"    [action {step}]: {tool_call.name}({tool_call.input})")

                if tool_call.name in TOOL_SWITCH:
                    tool_function = TOOL_SWITCH.get(tool_call.name)
                    try:
                        result = tool_function(**tool_function_args)
                    except Exception as exc:
                        result = (
                            f"Error in ReAct loop while running {tool_call.name}: {exc}"
                        )

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------

                elif (
                    tool_call.name == "greetings" or tool_call.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool

                    if tool_call.name == "greetings":
                        result = tool_function("greetings", tool_function_args)
                    elif tool_call.name == "farewell":
                        result = tool_function("farewell", tool_function_args)

                    print(f"{BLUE} greeting/farewell result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                # ------------------------------------

                elif (
                    tool_call.name == "add" or tool_call.name == "multiply"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["arithm"].execute_tool

                    if tool_call.name == "add":
                        result = tool_function("add", tool_function_args)
                    elif tool_call.name == "multiply":
                        result = tool_function("multiply", tool_function_args)

                    print(f"{BLUE} add/multiply result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                # ------------------------------------

                elif (
                    tool_call.name == "get_calendar_events"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["calendar"].execute_tool

                    if tool_call.name == "get_calendar_events":
                        result = tool_function(
                            "get_calendar_events", tool_function_args
                        )

                    print(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{tool_call.name}'"

                print(f"    [observation {step}]: {result}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )

            # all tool_result concatenated as prepared_tool_result
            if tool_results:
                prepared_tool_result = {"role": "user", "content": tool_results}

                conversation.append(prepared_tool_result)

            # self.debug_conversation(conversation)

        budget_content = "Reached the maximum number of reasoning steps without a final answer. Ask to finalize."
        budget_message = {"role": "user", "content": budget_content}
        conversation.append(budget_message)
        return budget_content

    def debug_conversation(self, conversation):
        for message in conversation:
            if message["role"] == "user":
                print(f"{BLUE}{message}{RESET}")
            elif message["role"] == "assistant":
                print(f"{GREEN}{message}{RESET}")
