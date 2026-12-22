from openai import OpenAI
import json
import logging
from llm import LLMProvider
from config import TOOL_SWITCH
from config import BLUE, GREEN, RESET
from context import get_openai_usage_metadata

logger = logging.getLogger(__name__)


class OpenAIProvider(LLMProvider):
    provider = "openai"

    def __init__(
        self, name, model, api_key, temperature, last_context_metadata, config, *args
    ):
        super().__init__(name, model, api_key, temperature, last_context_metadata)
        self.client = OpenAI(api_key=self.api_key)
        self.config = config
        self.args = args

    def __call__(self, conversation, mcp_managers: dict | None):

        # defining tool from self.args
        tools = list(self.args)

        self.debug_conversation(conversation)

        # initial response
        response = self.client.responses.create(
            model=self.model, instructions=self.config, input=conversation, tools=tools
        )

        print("after first response call")

        texts = [
            part.text
            for item in response.output
            if item.type == "message"
            for part in item.content
            if part.type == "output_text"
        ]
        text = "".join(texts)

        prepared_json_initial_response = {"role": "assistant", "content": text}

        self.last_context_metadata = get_openai_usage_metadata(response)

        # tool_calls built from item
        tool_calls = [item for item in response.output if item.type == "function_call"]

        if tool_calls:

            # this is using the response api format
            input_with_tools = list(response.output)

            prepared_input_with_tools = []

            # tool_result definition
            tool_results = []

            tool_calls_and_results = []
            tool_calls_and_results.append(input_with_tools)

            for tool_call in tool_calls:
                logger.info(f"TOOL CALL:{tool_call.name} {tool_call.arguments}")

                tool_call_json = {
                    "type": tool_call.type,
                    "call_id": tool_call.call_id,
                    "name": tool_call.name,
                    "arguments": tool_call.arguments,
                }

                prepared_input_with_tools.append(tool_call_json)

                if tool_call.name in TOOL_SWITCH:

                    tool_function = TOOL_SWITCH[tool_call.name]
                    logger.info(f"{BLUE}tool_function:{tool_function}{RESET}")
                    tool_function_args = json.loads(tool_call.arguments)
                    result = tool_function(**tool_function_args)

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------

                elif (
                    tool_call.name == "greetings" or tool_call.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool
                    tool_function_args = json.loads(tool_call.arguments)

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
                    tool_function_args = json.loads(tool_call.arguments)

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
                    tool_function_args = json.loads(tool_call.arguments)

                    if tool_call.name == "get_calendar_events":
                        result = tool_function(
                            "get_calendar_events", tool_function_args
                        )

                    logger.info(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{tool_call.name}'"

                tool_result = {
                    "type": "function_call_output",
                    "call_id": tool_call.call_id,
                    "output": json.dumps(result),
                }

                tool_results.append(tool_result)

            self.debug_conversation(conversation + prepared_input_with_tools)

            # final response
            response_with_tool = self.client.responses.create(
                model=self.model,
                instructions=self.config,
                input=conversation + prepared_input_with_tools + tool_results,
                tools=tools,
            )

            self.last_context_metadata = get_openai_usage_metadata(response)

            return (
                response_with_tool.output_text,
                response_with_tool,
                prepared_input_with_tools,
                tool_results,
            )

        else:

            return (
                response.output_text,
                response,
                prepared_json_initial_response,
                None,
            )

    def extract_text(self, model_turn):
        """Extract text content from an OpenAI message."""
        return model_turn.output_text

    def extract_function_calls(self, model_turn):
        # tool_calls built from item
        tool_calls = [
            item for item in model_turn.output if item.type == "function_call"
        ]
        return tool_calls

    def react_call(self, conversation, mcp_managers: dict | None, max_steps):
        """Extract the function_call part of a LLM (Actions)"""
        # defining tool from self.args
        tools = list(self.args)

        # self.debug_conversation(conversation)

        for step in range(1, max_steps + 1):

            # Initial response
            response = self.client.responses.create(
                model=self.model,
                instructions=self.config,
                input=conversation,
                tools=tools,
            )

            self.last_context_metadata = get_openai_usage_metadata(response)

            # Defining model turn
            model_turn = response
            print(f"{BLUE}--- model turn {step} ---{RESET}")

            # Extract Text
            thought = self.extract_text(model_turn)

            # Extract Tool calls
            tool_calls = self.extract_function_calls(model_turn)

            if thought:
                print(f"    [thought {step}]: {thought}")

            # Exiting ReAct loop
            if not tool_calls:
                return thought, response, conversation

            if tool_calls:
                # input_with_tools = list(response.output)

                prepared_input_with_tools = []

            # Actions
            tool_results = []
            for tool_call in tool_calls:

                tool_call_json = {
                    "type": tool_call.type,
                    "call_id": tool_call.call_id,
                    "name": tool_call.name,
                    "arguments": tool_call.arguments,
                }

                prepared_input_with_tools.append(tool_call_json)

                tool_function_args = json.loads(tool_call.arguments)
                print(f"    [action {step}]: {tool_call.name}({tool_call.arguments})")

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

                tool_result = {
                    "type": "function_call_output",
                    "call_id": tool_call.call_id,
                    "output": json.dumps(result),
                }

                tool_results.append(tool_result)

            conversation.extend(prepared_input_with_tools + tool_results)

        budget_content = "Reached the maximum number of reasoning steps without a final answer. Ask to finalize."
        budget_message = {"role": "assistant", "content": budget_content}
        conversation.append(budget_message)

        return budget_content, budget_message, conversation

    def debug_conversation(self, conversation):
        print("conversation from openai provider")
        for message in conversation:
            if message.get("role") is not None:
                if message["role"] == "user":
                    print(f"{BLUE}{message}{RESET}")
                elif message["role"] == "assistant":
                    print(f"{GREEN}{message}{RESET}")
            else:
                print(f"{GREEN}{message}{RESET}")
