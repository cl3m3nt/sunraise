from openai import OpenAI
import json
import logging
from llm import LLMProvider
from config import TOOL_SWITCH
from config import BLUE, GREEN, RESET
from context import get_openllm_usage_metadata

logger = logging.getLogger(__name__)


class OpenLLMProvider(LLMProvider):
    provider = "openLLM"

    def __init__(
        self,
        name,
        model,
        api_key,
        base_url,
        temperature,
        last_context_metadata,
        config,
        *args,
    ):
        super().__init__(name, model, api_key, temperature, last_context_metadata)
        self.base_url = base_url  # extra base_url attribute for open llm local model
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        self.config = config
        self.args = args

    def __call__(self, conversation, mcp_managers: dict | None):

        # defining tool from self.args
        tools = list(self.args)

        # initial response
        response = self.client.chat.completions.create(
            model=self.model,
            messages=conversation,
            temperature=self.temperature,
            tools=tools,
        )

        message = response.choices[0].message

        # required when no tool used
        prepared_json_initial_response = {
            "role": "assistant",
            "content": message.content,
            "tool_calls": message.tool_calls,
        }

        self.last_context_metadata = get_openllm_usage_metadata(response)

        # tool_calls built from item - similar to MistralAI api definition
        if getattr(message, "tool_calls", None):
            tool_calls = [
                item
                for item in response.choices[0].message.tool_calls
                if item.type == "function"
            ]

            if tool_calls:

                # the assistant_tool_message is required in the conversation by Mistral API
                assistant_tool_message = {
                    "role": "assistant",
                    "content": message.content,
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": "function",  # expected by openai chatCompletion endpoint, different from Mistral
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_call.function.arguments,
                            },
                        }
                        for tool_call in (
                            message.tool_calls
                        )  # iterating over tools here
                    ],
                }

                # tool_result definition
                tool_results = []

                # adding assistant_tool_message to tool_results
                tool_calls_and_results = []
                tool_calls_and_results.append(assistant_tool_message)

                for tool_call in tool_calls:

                    logger.info(
                        f"TOOL CALL:{tool_call.function.name} {tool_call.function.arguments}"
                    )

                    if tool_call.function.name in TOOL_SWITCH:
                        tool_function = TOOL_SWITCH[tool_call.function.name]
                        tool_func_args = json.loads(tool_call.function.arguments)

                        result = tool_function(**tool_func_args)

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                    # ------------------------------------

                    elif (
                        tool_call.function.name == "greetings"
                        or tool_call.function.name == "farewell"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["greetings"].execute_tool

                        if tool_call.function.name == "greetings":
                            result = tool_function(
                                "greetings", json.loads(tool_call.function.arguments)
                            )
                        elif tool_call.function.name == "farewell":
                            result = tool_function(
                                "farewell", json.loads(tool_call.function.arguments)
                            )

                        logger.info(f"{BLUE} greeting/farewell result:{result}{RESET}")

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                    # ------------------------------------

                    elif (
                        tool_call.function.name == "add"
                        or tool_call.function.name == "multiply"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["arithm"].execute_tool

                        if tool_call.function.name == "add":
                            result = tool_function(
                                "add", json.loads(tool_call.function.arguments)
                            )
                        elif tool_call.function.name == "multiply":
                            result = tool_function(
                                "multiply", json.loads(tool_call.function.arguments)
                            )

                        logger.info(f"{BLUE} add/multiply result:{result}{RESET}")

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                    # ------------------------------------
                    elif (
                        tool_call.function.name == "get_calendar_events"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["calendar"].execute_tool

                        if tool_call.function.name == "get_calendar_events":
                            result = tool_function(
                                "get_calendar_events",
                                json.loads(tool_call.function.arguments),
                            )

                        logger.info(
                            f"{BLUE} get calendar events result:{result}{RESET}"
                        )

                    else:
                        result = f"Error: unknown tool '{tool_call.function.name}'"

                    function_message = {
                        "role": "tool",
                        "name": tool_call.function.name,
                        "content": json.dumps(result),
                        "tool_call_id": tool_call.id,
                    }

                    # adding function message to tool_results
                    tool_results.append(function_message)

                    # appending tool calls and results
                    tool_calls_and_results.append(function_message)

                    # self.debug_conversation(conversation)

                # final response
                response_with_tool = self.client.chat.completions.create(
                    model=self.model,
                    messages=conversation + tool_calls_and_results,
                    temperature=self.temperature,
                    tools=tools,
                    stream=False,
                )

                self.last_context_metadata = get_openllm_usage_metadata(response)

                return (
                    response_with_tool.choices[0].message.content,  # agent_response_txt
                    response_with_tool,  # agent_response
                    assistant_tool_message,  # json_initial_response
                    tool_results,  # agent_prepared_tool_result
                )

        else:
            return (
                response.choices[0].message.content,  # agent_response_txt
                response,  # agent_response
                prepared_json_initial_response,  # json_initial_response
                None,  # agent_prepared_tool_result
            )

    def extract_text(self, model_turn) -> str:
        """Extract text content from an openai compatible message."""
        return model_turn.choices[0].message.content or ""

    def extract_function_calls(self, model_turn):
        """Extract the function_call part of a LLM (Actions)"""
        function_calls = None
        if model_turn.choices[0].message.tool_calls:
            for tool_call in model_turn.choices[0].message.tool_calls:
                assistant_tool_message = {
                    "role": "assistant",
                    "content": model_turn.choices[0].message.content,
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": "function",  # expected by openai chatCompletion endpoint, different from Mistral
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_call.function.arguments,
                            },
                        }
                        for tool_call in (
                            model_turn.choices[0].message.tool_calls
                        )  # iterating over tools here
                    ],
                }
            function_calls = assistant_tool_message

            return function_calls

    def react_call(self, conversation, mcp_managers: dict | None, max_steps):
        # defining tool from self.args
        tools = list(self.args)

        for step in range(1, max_steps + 1):
            print(f"{BLUE}--- model turn {step} ---{RESET}")

            # self.debug_conversation(conversation)

            # Initial response from model
            response = self.client.chat.completions.create(
                model=self.model,
                messages=conversation,
                temperature=self.temperature,
                tools=tools,
            )

            self.last_context_metadata = get_openllm_usage_metadata(response)

            # Defining model turn
            model_turn = response.choices[0].message

            # The text part from model
            thought = self.extract_text(response)

            # Multiple or parallel function calls
            function_calls = self.extract_function_calls(response)
            if function_calls is not None:
                conversation.append(function_calls)

            if thought:
                print(f"    [thought {step}]: {thought}")

            # Exiting ReAct loop
            if not function_calls:
                return thought, response, conversation

            # Actions
            tool_results = []
            # Appending tool results to conversation

            for tc in model_turn.tool_calls:

                print(
                    f"    [action {step}]: {tc.function.name}({tc.function.arguments})"
                )
                tool_function = TOOL_SWITCH.get(tc.function.name)
                tool_function_args = json.loads(tc.function.arguments)

                if tc.function.name in TOOL_SWITCH:
                    try:
                        result = tool_function(**tool_function_args)
                    except Exception as exc:
                        result = f"Error in ReAct loop while running {tc.function.name}: {exc}"

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------
                elif (
                    tc.function.name == "greetings" or tc.function.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool

                    if tc.function.name == "greetings":
                        result = tool_function("greetings", tool_function_args)
                    elif tc.function.name == "farewell":
                        result = tool_function("farewell", tool_function_args)

                    print(f"{BLUE} greeting/farewell result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                # ------------------------------------

                elif (
                    tc.function.name == "add" or tc.function.name == "multiply"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["arithm"].execute_tool

                    if tc.function.name == "add":
                        result = tool_function("add", tool_function_args)
                    elif tc.function.name == "multiply":
                        result = tool_function("multiply", tool_function_args)

                    print(f"{BLUE} add/multiply result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                # ------------------------------------

                elif (
                    tc.function.name == "get_calendar_events"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["calendar"].execute_tool

                    if tc.function.name == "get_calendar_events":
                        result = tool_function(
                            "get_calendar_events", tool_function_args
                        )

                    print(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{tc.function.name}'"

                print(f"    [observation {step}]: {result}")

                tool_result = {
                    "role": "tool",
                    "name": tc.function.name,
                    "content": json.dumps(result),
                    "tool_call_id": tc.id,
                }

                tool_results.append(tool_result)

            conversation.extend(tool_results)

        budget_content = "Reached the maximum number of reasoning steps without a final answer. Ask to finalize."
        budget_message = {"role": "assistant", "content": budget_content}
        conversation.append(budget_message)
        return budget_content, budget_message, conversation

    def debug_conversation(self, conversation):
        print("conversation from mistral provider")
        for message in conversation:
            if message["role"] == "user":
                print(f"{BLUE}{message}{RESET}")
            elif message["role"] == "tool":
                print(f"{GREEN}{message}{RESET}")
            elif message["role"] == "assistant":
                print(f"{GREEN}{message}{RESET}")
