import logging
from google import genai
from google.genai import types
from llm import LLMProvider
from config import TOOL_SWITCH
from config import BLUE, GREEN, RESET
from context import get_google_usage_metadata

logger = logging.getLogger(__name__)


class GoogleProvider(LLMProvider):
    provider = "google"

    def __init__(
        self, name, model, api_key, temperature, last_context_metadata, config, *args
    ):
        super().__init__(name, model, api_key, temperature, last_context_metadata)
        self.client = genai.Client(api_key=self.api_key)
        self.config = config
        self.args = args

    def __call__(self, conversation, mcp_managers: dict | None) -> str:

        # self.debug_conversation(conversation)

        # initial response
        response = self.client.models.generate_content(
            model=self.model, contents=conversation, config=self.config
        )

        # this has to be re-evaluated with regard to google gemini expected API
        prepared_json_initial_response = {
            "role": "model",
            "content": response.candidates[0].content,
        }

        self.last_context_metadata = get_google_usage_metadata(response)

        # tool_calls built from part
        tool_calls = [
            part
            for part in response.candidates[0].content.parts
            if getattr(part, "function_call")
        ]

        if tool_calls:

            # tool_result definition
            temp = []

            prepared_input_with_tools = {
                "role": "model",
                "parts": [
                    {
                        "function_call": {
                            "args": tool_call.function_call.args,
                            "id": tool_call.function_call.id,
                            "name": tool_call.function_call.name,
                        },
                        "thought_signature": tool_call.thought_signature,
                    }
                    for tool_call in tool_calls
                ],
            }

            for tool_call in tool_calls:

                if getattr(tool_call, "function_call", None):
                    tool_call_function = tool_call.function_call

                    logger.info(
                        "TOOL CALL:tool_call_function.name tool_call_function.args"
                    )

                    if tool_call_function.name in TOOL_SWITCH:
                        tool_function = TOOL_SWITCH[tool_call_function.name]
                        logger.info(f"{BLUE}tool_function:{tool_function}{RESET}")
                        result = tool_function(**tool_call_function.args)
                        logger.info(f"{BLUE} tools result:{result}{RESET}")
                        temp.append({"name": tool_call_function.name, "result": result})

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                    # ------------------------------------

                    elif (
                        tool_call_function.name == "greetings"
                        or tool_call_function.name == "farewell"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["greetings"].execute_tool

                        if tool_call_function.name == "greetings":
                            result = tool_function("greetings", tool_call_function.args)
                        elif tool_call_function.name == "farewell":
                            result = tool_function("farewell", tool_call_function.args)

                        temp.append({"name": tool_call_function.name, "result": result})

                        logger.info(f"{BLUE} greeting/farewell result:{result}{RESET}")

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                    # ------------------------------------

                    elif (
                        tool_call_function.name == "add"
                        or tool_call_function.name == "multiply"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["arithm"].execute_tool

                        if tool_call_function.name == "add":
                            result = tool_function("add", tool_call_function.args)
                        elif tool_call_function.name == "multiply":
                            result = tool_function("multiply", tool_call_function.args)

                        temp.append({"name": tool_call_function.name, "result": result})

                        logger.info(f"{BLUE} add/multiply result:{result}{RESET}")

                    # ------------------------------------
                    # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                    # ------------------------------------
                    elif (
                        tool_call_function.name == "get_calendar_events"
                    ) and mcp_managers is not None:

                        tool_function = mcp_managers["calendar"].execute_tool

                        if tool_call_function.name == "get_calendar_events":
                            result = tool_function(
                                "get_calendar_events", tool_call_function.args
                            )
                        temp.append({"name": tool_call_function.name, "result": result})

                        logger.info(
                            f"{BLUE} get calendar events result:{result}{RESET}"
                        )

                    else:
                        result = f"Error: unknown tool '{tool_call_function.name}'"

            # all tool_result concatenated as prepared_tool_result
            tool_results = {
                "role": "user",
                "parts": [
                    {
                        "function_response": {
                            # "id": tool_call.function_call.id,
                            "name": tool_call_result["name"],
                            "response": {"result": tool_call_result["result"]},
                        },
                        # "thought_signature": tool_call.thought_signature
                    }
                    for tool_call_result in temp  # iterating over results
                ],
            }

            # final response
            response_with_tool = self.client.models.generate_content(
                model=self.model,
                contents=[
                    *conversation,
                    response.candidates[0].content,
                    prepared_input_with_tools,
                    tool_results,
                ],
                config=self.config,
            )

            self.last_context_metadata = get_google_usage_metadata(response)

            return (
                response_with_tool.text,
                response_with_tool,
                prepared_input_with_tools,
                tool_results,
            )
        else:

            print(response.text)

            return (response.text, response, prepared_json_initial_response, None)

    def extract_text(self, model_turn) -> str:
        """Extract Text from LLM response"""

        texts = []

        for part in model_turn.parts:
            if getattr(part, "text", None):
                text = part.text
                texts.append(text)

        return "\n".join(texts).strip()

    def extract_function_calls(self, model_turn):
        """Extract the function_call part of a LLM (Actions)"""

        tool_calls = []

        for part in model_turn.parts:

            if getattr(part, "function_call", None):
                tool_calls.append(part)

        return tool_calls

    def react_call(self, conversation, mcp_managers, max_steps):

        # self.debug_conversation(conversation)

        for step in range(1, max_steps + 1):

            # Initial response from model
            response = self.client.models.generate_content(
                model=self.model, contents=conversation, config=self.config
            )

            self.last_context_metadata = get_google_usage_metadata(response)

            # Defining model turn
            model_turn = response.candidates[0].content
            print(f"{BLUE}--- model turn {step} ---{RESET}")

            # Record the model's turn

            # The text part from model
            thought = self.extract_text(model_turn)

            # Multiple or parallel function calls
            tool_calls = self.extract_function_calls(model_turn)

            if thought:
                print(f"  [thought {step}]: {thought}")

            # No tool calls -> the model is done reasoning, this is the answer.
            if not tool_calls:
                return thought or response.text, response, conversation

            if tool_calls:

                # tool_result definition
                temp = []

                prepared_input_with_tools = {
                    "role": "model",
                    "parts": [
                        {
                            "function_call": {
                                "args": tool_call.function_call.args,
                                "id": tool_call.function_call.id,
                                "name": tool_call.function_call.name,
                            },
                            "thought_signature": tool_call.thought_signature,
                        }
                        for tool_call in tool_calls
                    ],
                }

            # Otherwise execute each requested tool and feed observations back.
            observation_parts = []
            for tool_call in tool_calls:
                print(
                    f"  [action {step}]: {tool_call.function_call.name}({dict(tool_call.function_call.args)})"
                )

                if tool_call.function_call.name in TOOL_SWITCH:
                    tool_function = TOOL_SWITCH.get(tool_call.function_call.name)

                    try:
                        result = tool_function(**tool_call.function_call.args)
                        temp.append(
                            {"name": tool_call.function_call.name, "result": result}
                        )

                    except Exception as exc:  # surface tool errors back to the model
                        result = f"Error in ReAct loop while running {tool_call.function_call.name}: {exc}"

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------

                elif (
                    tool_call.function_call.name == "greetings"
                    or tool_call.function_call.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool

                    if tool_call.function_call.name == "greetings":
                        result = tool_function(
                            "greetings", tool_call.function_call.args
                        )
                        temp.append(
                            {"name": tool_call.function_call.name, "result": result}
                        )
                    elif tool_call.function_call.name == "farewell":
                        result = tool_function("farewell", tool_call.function_call.args)
                        temp.append(
                            {"name": tool_call.function_call.name, "result": result}
                        )

                    print(f"{BLUE} greeting/farewell result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                # ------------------------------------

                elif (
                    tool_call.function_call.name == "add"
                    or tool_call.function_call.name == "multiply"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["arithm"].execute_tool

                    if tool_call.function_call.name == "add":
                        result = tool_function("add", tool_call.function_call.args)
                        temp.append(
                            {"name": tool_call.function_call.name, "result": result}
                        )
                    elif tool_call.function_call.name == "multiply":
                        result = tool_function("multiply", tool_call.function_call.args)
                        temp.append(
                            {"name": tool_call.function_call.name, "result": result}
                        )
                    print(f"{BLUE} add/multiply result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                # ------------------------------------

                elif (
                    tool_call.function_call.name == "get_calendar_events"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["calendar"].execute_tool

                    if tool_call.function_call.name == "get_calendar_events":
                        result = tool_function(
                            "get_calendar_events", tool_call.function_call.args
                        )
                    temp.append(
                        {"name": tool_call.function_call.name, "result": result}
                    )
                    print(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{tool_call.function_call.name}'"

                print(f"  [observation {step}]: {result}")
                # is this sill required ?
                observation_parts.append(
                    types.Part.from_function_response(
                        name=tool_call.function_call.name, response={"result": result}
                    )
                )

            # all tool_result concatenated as prepared_tool_result
            tool_results = {
                "role": "user",
                "parts": [
                    {
                        "function_response": {
                            # "id": tool_call.function_call.id,
                            "name": tool_call_result["name"],
                            "response": {"result": tool_call_result["result"]},
                        },
                        # "thought_signature": tool_call.thought_signature
                    }
                    for tool_call_result in temp  # iterating over results
                ],
            }

            temp = [prepared_input_with_tools, tool_results]
            conversation = conversation + temp

        budget_content = "Reached the maximum number of reasoning steps without a final answer. Ask to finalize"
        budget_message = {"role": "model", "parts": [{"text": budget_content}]}
        return budget_content, budget_message, conversation

    def debug_conversation(self, conversation):
        for message in conversation:
            if message["role"] == "user":
                print(f"{BLUE}{message}{RESET}")
            elif message["role"] == "model":
                print(f"{GREEN}{message}{RESET}")
