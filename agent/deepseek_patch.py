"""
Monkey patch for LangChain to fix DeepSeek tool call argument parsing
This module patches the AIMessage class to automatically parse JSON string arguments
"""
import json
from typing import Any
from langchain_core.messages import AIMessage as OriginalAIMessage
from pydantic import model_validator


# Store the original AIMessage class
_original_ai_message = OriginalAIMessage


class PatchedAIMessage(OriginalAIMessage):
    """Patched AIMessage that parses tool call string arguments to dicts"""
    
    @model_validator(mode='before')
    @classmethod
    def parse_tool_call_args(cls, data: Any) -> Any:
        """
        Pydantic validator that runs BEFORE field validation.
        This parses tool call string arguments to dictionaries.
        """
        if isinstance(data, dict) and 'tool_calls' in data:
            tool_calls = data.get('tool_calls', [])
            if tool_calls:
                parsed_calls = []
                for tool_call in tool_calls:
                    if isinstance(tool_call, dict):
                        # Make a copy
                        tc = tool_call.copy()
                        
                        # Parse args if it's a string
                        if 'args' in tc and isinstance(tc['args'], str):
                            try:
                                tc['args'] = json.loads(tc['args'])
                            except (json.JSONDecodeError, TypeError):
                                # If parsing fails, leave as-is
                                pass
                        
                        parsed_calls.append(tc)
                    else:
                        parsed_calls.append(tool_call)
                
                data['tool_calls'] = parsed_calls
        
        return data


def apply_patch():
    """Apply the monkey patch to LangChain"""
    import langchain_core.messages
    
    # Replace AIMessage with our patched version
    langchain_core.messages.AIMessage = PatchedAIMessage
    
    # Also patch in langchain_openai if it's imported
    try:
        import langchain_openai.chat_models.base
        if hasattr(langchain_openai.chat_models.base, 'AIMessage'):
            langchain_openai.chat_models.base.AIMessage = PatchedAIMessage
    except ImportError:
        pass
    
    print("✅ Applied DeepSeek compatibility patch to AIMessage")


def remove_patch():
    """Remove the monkey patch"""
    import langchain_core.messages
    langchain_core.messages.AIMessage = _original_ai_message
    
    try:
        import langchain_openai.chat_models.base
        if hasattr(langchain_openai.chat_models.base, 'AIMessage'):
            langchain_openai.chat_models.base.AIMessage = _original_ai_message
    except ImportError:
        pass
    
    print("❌ Removed DeepSeek compatibility patch from AIMessage")

