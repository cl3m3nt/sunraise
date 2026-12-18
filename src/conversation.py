import base64
import json
from datetime import datetime
from pathlib import Path
from google.genai import types
from openai.types.responses import ResponseFunctionToolCall, ResponseReasoningItem
from anthropic.types import TextBlock, ToolUseBlock

_BYTES_KEY = "__bytes__"


def save_conversation(agent, conversation, conversation_uuid, timestamp):
    """Save User/Agent conversation locally"""
    folder_path = "conversation/conversation_" + timestamp
    Path(folder_path).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    with open(
        f"{folder_path}/conversation_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json",
        "w",
    ) as f:
        json.dump(conversation, f, ensure_ascii=False)
    print(
        f"Saving conversation in {folder_path}/conversation_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json"
    )
    return f"{folder_path}/conversation_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json"


def save_conversation_raw(agent, conversation_raw, conversation_uuid, timestamp):
    """Save User/Agent conversation locally"""
    folder_path = "conversation/conversation_" + timestamp
    Path(folder_path).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    with open(
        f"{folder_path}/conversation_raw_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json",
        "w",
    ) as f:
        json.dump(conversation_raw, f)
    print(
        f"Saving conversation in {folder_path}/conversation_raw_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json"
    )
    return f"{folder_path}/conversation_raw_{agent.LLMProvider.name}_{timestamp}_{conversation_uuid}.json"


def _encode_bytes(obj):
    """Recursively replace bytes (e.g. thought_signature) with a base64 marker."""
    if isinstance(obj, bytes):
        return {_BYTES_KEY: base64.b64encode(obj).decode("ascii")}
    if isinstance(obj, dict):
        return {k: _encode_bytes(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_encode_bytes(v) for v in obj]
    return obj


def get_anthropic_conversation_raw(conversation_raw):
    for message in conversation_raw:
        print(message)


def serialize_anthropic_conversation_raw(conversation_raw):
    out = []
    for message in conversation_raw:
        if type(message) is not dict:
            message_dict = message.model_dump(mode="json")
            out.append(message_dict)
        else:
            out.append(message)
    return out


def serialize_anthropic_conversation(conversation):
    """Helper to serialize TextBlock and ToolBlock from anthropic conversation"""
    out = []
    for message in conversation:
        if message["role"] == "user":  # apply for user prompt or tool_result type
            out.append(message)
        elif message["role"] == "assistant":
            new_blocks = []
            if type(message["content"]) is not str:  # otherwise appending directly
                for block in message["content"]:
                    if type(block) in [TextBlock, ToolUseBlock]:
                        block = block.model_dump(mode="json", exclude_none=True)
                        new_blocks.append(block)
                message = {**message, "content": new_blocks}
            out.append(message)  # appending message directly or after reprocessing
    return out


def serialize_google_conversation(conversation):
    """Faithful, JSON-safe view of a mixed list (plain dicts + genai Content)."""
    out = []
    for item in conversation:
        if isinstance(item, types.Content):
            out.append(_encode_bytes(item.model_dump(exclude_none=True)))
        else:
            out.append(_encode_bytes(item))
    return out


def serialize_openai_conversation(conversation):
    """Helper to serialize ResponseFunctionToolCall from openai conversation"""
    out = []
    for c in conversation:
        if isinstance(c, (ResponseFunctionToolCall, ResponseReasoningItem)):
            # to_json() returns a JSON string; convert to a plain Python object for json.dump
            c = json.loads(c.to_json())
        # if type(c) in [ResponseFunctionToolCall, ResponseReasoningItem]:
        #   c = c.to_json()
        out.append(c)
    return out
