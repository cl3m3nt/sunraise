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

        prepared_json_initial_response = {
            "role": "assistant",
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

        function_calls = []

        for part in model_turn.parts:

            if getattr(part, "function_call", None):
                function_call = part.function_call
                function_calls.append(function_call)

        return function_calls

    def react_call(self, conversation, mcp_managers, max_steps):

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
            conversation.append(model_turn)

            # The text part from model
            thought = self.extract_text(model_turn)

            # Multiple or parallel function calls
            function_calls = self.extract_function_calls(model_turn)

            if thought:
                print(f"  [thought {step}]: {thought}")

            # No tool calls -> the model is done reasoning, this is the answer.
            if not function_calls:
                return thought or response.text

            # Otherwise execute each requested tool and feed observations back.
            observation_parts = []
            for fc in function_calls:
                print(f"  [action {step}]: {fc.name}({dict(fc.args)})")

                if fc.name in TOOL_SWITCH:
                    tool_function = TOOL_SWITCH.get(fc.name)

                    try:
                        result = tool_function(**fc.args)
                    except Exception as exc:  # surface tool errors back to the model
                        result = f"Error in ReAct loop while running {fc.name}: {exc}"

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for GREETINGS server
                # ------------------------------------

                elif (
                    fc.name == "greetings" or fc.name == "farewell"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["greetings"].execute_tool

                    if fc.name == "greetings":
                        result = tool_function("greetings", fc.args)
                    elif fc.name == "farewell":
                        result = tool_function("farewell", fc.args)

                    print(f"{BLUE} greeting/farewell result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for ARITHM server
                # ------------------------------------

                elif (
                    fc.name == "add" or fc.name == "multiply"
                ) and mcp_managers is not None:

                    tool_function = mcp_managers["arithm"].execute_tool

                    if fc.name == "add":
                        result = tool_function("add", fc.args)
                    elif fc.name == "multiply":
                        result = tool_function("multiply", fc.args)

                    print(f"{BLUE} add/multiply result:{result}{RESET}")

                # ------------------------------------
                # INSTANTIATING TOOL_FUNCTION FROM MCP_MANAGER for CALENDAR server
                # ------------------------------------

                elif (fc.name == "get_calendar_events") and mcp_managers is not None:

                    tool_function = mcp_managers["calendar"].execute_tool

                    if fc.name == "get_calendar_events":
                        result = tool_function("get_calendar_events", fc.args)

                    print(f"{BLUE} get calendar events result:{result}{RESET}")

                else:
                    result = f"Error: unknown tool '{fc.name}'"

                print(f"  [observation {step}]: {result}")
                observation_parts.append(
                    types.Part.from_function_response(
                        name=fc.name, response={"result": result}
                    )
                )

            # Observations are sent back as a user turn for the next iteration.
            conversation.append(types.Content(role="user", parts=observation_parts))

        budget_message = "Reached the maximum number of reasoning steps without a final answer. Ask to finalize"
        conversation.append(
            types.Content(role="model", parts=[types.Part(text=budget_message)])
        )
        return budget_message

    def debug_conversation(self, conversation):
        for message in conversation:
            if message["role"] == "user":
                print(f"{BLUE}{message}{RESET}")
            elif message["role"] == "assistant":
                print(f"{GREEN}{message}{RESET}")
