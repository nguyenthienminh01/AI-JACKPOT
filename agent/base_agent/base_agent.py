"""
BaseAgent class - Base class for trading agents
Encapsulates core functionality including MCP tool management, AI agent creation, and trading execution
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent
from dotenv import load_dotenv

# Import ChatOpenAI dynamically to avoid dependency issues
try:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import AIMessage
    from langchain_core.outputs import ChatGeneration, ChatResult
    HAS_OPENAI_LANGCHAIN = True
except ImportError:
    try:
        from langchain.chat_models import ChatOpenAI
        from langchain_core.messages import AIMessage
        from langchain_core.outputs import ChatGeneration, ChatResult
        HAS_OPENAI_LANGCHAIN = True
    except ImportError:
        HAS_OPENAI_LANGCHAIN = False

# Import project tools
import sys
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from tools.general_tools import extract_conversation, extract_tool_messages, get_config_value, write_config_value
from tools.price_tools import add_no_trade_record
from prompts.agent_prompt import get_agent_system_prompt, STOP_SIGNAL

# Load environment variables
load_dotenv()

# Apply DeepSeek compatibility patch
# This patches AIMessage to parse tool call string arguments to dicts
try:
    from agent.deepseek_patch import apply_patch
    # apply_patch()
except ImportError:
    print("Warning: Could not import DeepSeek patch module")


# Custom ChatOpenAI wrapper to fix DeepSeek tool call argument parsing
class ChatOpenAIWithArgsParsing(ChatOpenAI):
    """
    Custom ChatOpenAI wrapper that automatically parses tool call arguments
    from JSON strings to dictionaries. This fixes compatibility with DeepSeek
    and other models that return tool arguments as strings.
    
    This wrapper intercepts at the _generate level to parse arguments in the
    raw OpenAI response BEFORE LangChain processes it into AIMessage objects.
    """
    
    def _generate(
        self,
        messages: List[Any],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> Any:
        """
        Override _generate to parse tool call arguments before processing.
        This is called before _create_chat_result, so we can fix the response early.
        """
        # Call parent's _generate to get the raw response
        result = super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
        
        # Parse tool call arguments in the result
        if hasattr(result, 'generations'):
            for generation in result.generations:
                if hasattr(generation, 'message') and hasattr(generation.message, 'additional_kwargs'):
                    additional_kwargs = generation.message.additional_kwargs
                    
                    # Check for tool_calls in additional_kwargs
                    if 'tool_calls' in additional_kwargs and additional_kwargs['tool_calls']:
                        parsed_tool_calls = []
                        for tool_call in additional_kwargs['tool_calls']:
                            if isinstance(tool_call, dict):
                                tc = tool_call.copy()
                                
                                # Parse function arguments if it's in the OpenAI format
                                if 'function' in tc and isinstance(tc['function'], dict):
                                    if 'arguments' in tc['function'] and isinstance(tc['function']['arguments'], str):
                                        try:
                                            # Parse JSON string to dict
                                            tc['function']['arguments'] = json.loads(tc['function']['arguments'])
                                        except (json.JSONDecodeError, TypeError):
                                            pass
                                
                                parsed_tool_calls.append(tc)
                            else:
                                parsed_tool_calls.append(tool_call)
                        
                        additional_kwargs['tool_calls'] = parsed_tool_calls
                
                # Also check if tool_calls are directly on the message
                if hasattr(generation, 'message') and hasattr(generation.message, 'tool_calls'):
                    if generation.message.tool_calls:
                        parsed_calls = []
                        for tc in generation.message.tool_calls:
                            if isinstance(tc, dict):
                                tool_call = tc.copy()
                                
                                # Parse args if it's a string
                                if 'args' in tool_call and isinstance(tool_call['args'], str):
                                    try:
                                        tool_call['args'] = json.loads(tool_call['args'])
                                    except (json.JSONDecodeError, TypeError):
                                        pass
                                
                                parsed_calls.append(tool_call)
                            else:
                                parsed_calls.append(tc)
                        
                        # Update the message's tool_calls
                        generation.message.tool_calls = parsed_calls
        
        return result
    
    async def _agenerate(
        self,
        messages: List[Any],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> Any:
        """
        Override async _agenerate to parse tool call arguments before processing.
        """
        # Call parent's _agenerate to get the raw response
        result = await super()._agenerate(messages, stop=stop, run_manager=run_manager, **kwargs)
        
        # Parse tool call arguments in the result (same logic as _generate)
        if hasattr(result, 'generations'):
            for generation in result.generations:
                if hasattr(generation, 'message') and hasattr(generation.message, 'additional_kwargs'):
                    additional_kwargs = generation.message.additional_kwargs
                    
                    # Check for tool_calls in additional_kwargs
                    if 'tool_calls' in additional_kwargs and additional_kwargs['tool_calls']:
                        parsed_tool_calls = []
                        for tool_call in additional_kwargs['tool_calls']:
                            if isinstance(tool_call, dict):
                                tc = tool_call.copy()
                                
                                # Parse function arguments if it's in the OpenAI format
                                if 'function' in tc and isinstance(tc['function'], dict):
                                    if 'arguments' in tc['function'] and isinstance(tc['function']['arguments'], str):
                                        try:
                                            # Parse JSON string to dict
                                            tc['function']['arguments'] = json.loads(tc['function']['arguments'])
                                        except (json.JSONDecodeError, TypeError):
                                            pass
                                
                                parsed_tool_calls.append(tc)
                            else:
                                parsed_tool_calls.append(tool_call)
                        
                        additional_kwargs['tool_calls'] = parsed_tool_calls
                
                # Also check if tool_calls are directly on the message
                if hasattr(generation, 'message') and hasattr(generation.message, 'tool_calls'):
                    if generation.message.tool_calls:
                        parsed_calls = []
                        for tc in generation.message.tool_calls:
                            if isinstance(tc, dict):
                                tool_call = tc.copy()
                                
                                # Parse args if it's a string
                                if 'args' in tool_call and isinstance(tool_call['args'], str):
                                    try:
                                        tool_call['args'] = json.loads(tool_call['args'])
                                    except (json.JSONDecodeError, TypeError):
                                        pass
                                
                                parsed_calls.append(tool_call)
                            else:
                                parsed_calls.append(tc)
                        
                        # Update the message's tool_calls
                        generation.message.tool_calls = parsed_calls
        
        return result




class BaseAgent:
    """
    Base class for trading agents
    
    Main functionalities:
    1. MCP tool management and connection
    2. AI agent creation and configuration
    3. Trading execution and decision loops
    4. Logging and management
    5. Position and configuration management
    """
    
    # Import stock constants
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
    from configs.vn_stocks_constants import VN_STOCKS, NASDAQ_100_STOCKS

    # Default stock symbols - using Vietnamese stocks for Vietnamese trading
    DEFAULT_STOCK_SYMBOLS = VN_STOCKS
    
    def __init__(
        self,
        signature: str,
        basemodel: str,
        stock_symbols: Optional[List[str]] = None,
        mcp_config: Optional[Dict[str, Dict[str, Any]]] = None,
        log_path: Optional[str] = None,
        max_steps: int = 10,
        max_retries: int = 3,
        base_delay: float = 0.5,
        google_api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        openai_base_url: Optional[str] = None,
        initial_cash: float = 10000.0,
        init_date: str = "2025-10-13",
        delay_enabled: bool = False,
        min_request_interval: Optional[float] = None,
        max_requests_per_minute: Optional[int] = None
    ):
        """
        Initialize BaseAgent

        Args:
            signature: Agent signature/name
            basemodel: Base model name
            stock_symbols: List of stock symbols, defaults to NASDAQ 100
            mcp_config: MCP tool configuration, including port and URL information
            log_path: Log path, defaults to ./data/agent_data
            max_steps: Maximum reasoning steps
            max_retries: Maximum retry attempts
            base_delay: Base delay time for retries
            google_api_key: Google API key
            openai_api_key: OpenAI-compatible API key (for Groq, etc.)
            openai_base_url: OpenAI-compatible base URL
            initial_cash: Initial cash amount
            init_date: Initialization date
            delay_enabled: Whether to enable rate limiting
            min_request_interval: Minimum seconds between requests (for rate limiting)
            max_requests_per_minute: Maximum requests per minute (for rate limiting)
        """
        self.signature = signature
        self.basemodel = basemodel
        self.stock_symbols = stock_symbols or self.DEFAULT_STOCK_SYMBOLS
        self.max_steps = max_steps
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.initial_cash = initial_cash
        self.init_date = init_date
        self.delay_enabled = delay_enabled

        # Rate limiting for free models - use provided values or defaults
        self.request_count = 0
        self.last_request_time = 0
        self.min_request_interval = min_request_interval or 2.0  # Minimum 2 seconds between requests
        self.max_requests_per_minute = max_requests_per_minute or 10  # Max 10 requests per minute
        
        # Set API configuration
        self.google_api_key = google_api_key or os.getenv("GOOGLE_API_KEY")
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self.openai_base_url = openai_base_url or os.getenv("OPENAI_BASE_URL")
        
        # Set MCP configuration
        self.mcp_config = mcp_config or self._get_default_mcp_config()
        
        # Set log path
        self.base_log_path = log_path or "./data/agent_data"
        
        # Initialize components
        self.client: Optional[MultiServerMCPClient] = None
        self.tools: Optional[List] = None
        self.model: Optional[Union[ChatGoogleGenerativeAI, ChatOpenAI]] = None
        self.agent: Optional[Any] = None
        
        # Data paths
        self.data_path = os.path.join(self.base_log_path, self.signature)
        self.position_file = os.path.join(self.data_path, "position", "position.jsonl")
        
    def _get_default_mcp_config(self) -> Dict[str, Dict[str, Any]]:
        """Get default MCP configuration"""
        return {
            "math": {
                "transport": "streamable_http",
                "url": f"http://localhost:{os.getenv('MATH_HTTP_PORT', '8000')}/mcp",
            },
            "stock_local": {
                "transport": "streamable_http",
                "url": f"http://localhost:{os.getenv('GETPRICE_HTTP_PORT', '8003')}/mcp",
            },
            "search": {
                "transport": "streamable_http",
                "url": f"http://localhost:{os.getenv('SEARCH_HTTP_PORT', '8001')}/mcp",
            },
            "trade": {
                "transport": "streamable_http",
                "url": f"http://localhost:{os.getenv('TRADE_HTTP_PORT', '8002')}/mcp",
            },
        }
    
    async def initialize(self) -> None:
        """Initialize MCP client and AI model"""
        print(f"Initializing agent: {self.signature}")

        # Validate Google API configuration
        if not self.google_api_key:
            raise ValueError("Google API key not set. Please configure GOOGLE_API_KEY in environment or config file.")

        # Try to initialize MCP client with better error handling
        await self._initialize_mcp_client()

        try:
            # Create AI model based on provider
            if "gemini" in self.basemodel.lower():
                # Google Gemini
                if not self.google_api_key:
                    raise ValueError("Google API key not set for Gemini model")
                self.model = ChatGoogleGenerativeAI(
                    model=self.basemodel,
                    api_key=self.google_api_key,
                    max_retries=3,
                    timeout=30
                )
            elif "groq" in self.basemodel.lower():
                # Groq (OpenAI compatible)
                if not HAS_OPENAI_LANGCHAIN:
                    raise ImportError("langchain_openai not installed. Please install: pip install langchain-openai")
                if not self.openai_api_key:
                    raise ValueError("OpenAI API key not set for Groq model")
                self.model = ChatOpenAIWithArgsParsing(
                    model=self.basemodel.replace("groq/", ""),  # Remove groq/ prefix
                    openai_api_key=self.openai_api_key,
                    openai_api_base=self.openai_base_url or "https://api.groq.com/openai/v1",
                    max_retries=3,
                    timeout=30
                )
            else:
                # Default to OpenAI-compatible (can be used for other providers)
                if not HAS_OPENAI_LANGCHAIN:
                    raise ImportError("langchain_openai not installed. Please install: pip install langchain-openai")
                if not self.openai_api_key:
                    raise ValueError("OpenAI API key not set for this model")
                self.model = ChatOpenAIWithArgsParsing(
                    model=self.basemodel,
                    openai_api_key=self.openai_api_key,
                    openai_api_base=self.openai_base_url,
                    max_retries=3,
                    timeout=120
                )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize AI model: {e}")

        # Note: agent will be created in run_trading_session() based on specific date
        # because system_prompt needs the current date and price information

        print(f"Agent {self.signature} initialization completed")

    async def _initialize_mcp_client(self) -> None:
        """Initialize MCP client with robust error handling"""
        print("Initializing MCP client...")

        # Temporarily disable MCP to test agent initialization
        # print("WARNING: MCP services disabled for testing - agent will run without tools")
        # self.client = None
        # self.tools = []
        # return

        # Test each MCP service individually
        working_config = {}
        for service_name, service_config in self.mcp_config.items():
            try:
                print(f"Testing {service_name} service at {service_config['url']}...")
                # Try to create a client for just this service
                test_config = {service_name: service_config}
                test_client = MultiServerMCPClient(test_config)

                # Try to get tools with a timeout
                import asyncio
                tools = await asyncio.wait_for(test_client.get_tools(), timeout=10.0)

                if tools:
                    working_config[service_name] = service_config
                    print(f"[OK] {service_name} service working ({len(tools)} tools)")
                else:
                    print(f"[WARN] {service_name} service returned no tools")

            except asyncio.TimeoutError:
                print(f"[FAIL] {service_name} service timed out")
            except Exception as e:
                print(f"[FAIL] {service_name} service failed: {e}")

        if not working_config:
            print("Warning: No MCP services are working. Agent will run without tools.")
            self.client = None
            self.tools = []
            return

        print(f"Using {len(working_config)} working MCP services: {list(working_config.keys())}")

        try:
            # Create client with only working services
            self.client = MultiServerMCPClient(working_config)
            self.tools = await self.client.get_tools()

            if self.tools:
                print(f"Successfully loaded {len(self.tools)} MCP tools")
                for tool in self.tools:
                    print(f"  - {tool.name}")
            else:
                print("Warning: No tools loaded despite working services")

        except Exception as e:
            print(f"Failed to create MCP client with working services: {e}")
            self.client = None
            self.tools = []
        
        try:
            # Create AI model based on provider
            if "gemini" in self.basemodel.lower():
                # Google Gemini
                if not self.google_api_key:
                    raise ValueError("Google API key not set for Gemini model")
                self.model = ChatGoogleGenerativeAI(
                    model=self.basemodel,
                    api_key=self.google_api_key,
                    max_retries=3,
                    timeout=120
                )
            elif "groq" in self.basemodel.lower():
                # Groq (OpenAI compatible)
                if not HAS_OPENAI_LANGCHAIN:
                    raise ImportError("langchain_openai not installed. Please install: pip install langchain-openai")
                if not self.openai_api_key:
                    raise ValueError("OpenAI API key not set for Groq model")
                self.model = ChatOpenAIWithArgsParsing(
                    model=self.basemodel.replace("groq/", ""),  # Remove groq/ prefix
                    openai_api_key=self.openai_api_key,
                    openai_api_base=self.openai_base_url or "https://api.groq.com/openai/v1",
                    max_retries=3,
                    timeout=120
                )
            else:
                # Default to OpenAI-compatible (can be used for other providers)
                if not HAS_OPENAI_LANGCHAIN:
                    raise ImportError("langchain_openai not installed. Please install: pip install langchain-openai")
                if not self.openai_api_key:
                    raise ValueError("OpenAI API key not set for this model")

                # Strip provider prefix from model name if present
                model_name = self.basemodel
                if "/" in model_name:
                    model_name = model_name.split("/", 1)[1]  # Take everything after the first "/"

                self.model = ChatOpenAIWithArgsParsing(
                    model=model_name,
                    openai_api_key=self.openai_api_key,
                    openai_api_base=self.openai_base_url,
                    max_retries=3,
                    timeout=120
                )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize AI model: {e}")


        # Note: agent will be created in run_trading_session() based on specific date
        # because system_prompt needs the current date and price information

        print(f"Agent {self.signature} initialization completed")
    
    def _setup_logging(self, today_date: str) -> str:
        """Set up log file path"""
        log_path = os.path.join(self.base_log_path, self.signature, 'log', today_date)
        if not os.path.exists(log_path):
            os.makedirs(log_path)
        return os.path.join(log_path, "log.jsonl")
    
    def _log_message(self, log_file: str, new_messages: List[Dict[str, str]]) -> None:
        """Log messages to log file"""
        log_entry = {
            # "timestamp": datetime.now().isoformat(),
            "signature": self.signature,
            "new_messages": new_messages
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    

    def _apply_rate_limiting(self):
        """Apply rate limiting if delay_enabled is True"""
        if not self.delay_enabled:
            return

        import time
        current_time = time.time()

        # Check minimum interval between requests
        time_since_last_request = current_time - self.last_request_time
        if time_since_last_request < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last_request
            print(f"Rate limiting: Sleeping {sleep_time:.1f} seconds")
            time.sleep(sleep_time)

        # Check requests per minute limit (sliding window)
        # Reset counter if more than a minute has passed
        if time_since_last_request > 60:
            self.request_count = 0

        if self.request_count >= self.max_requests_per_minute:
            sleep_time = 60 - time_since_last_request
            if sleep_time > 0:
                print(f"Rate limiting: Reached {self.max_requests_per_minute} requests/minute, sleeping {sleep_time:.1f} seconds")
                time.sleep(sleep_time)
            self.request_count = 0

        self.request_count += 1
        self.last_request_time = time.time()

    async def _ainvoke_with_retry(self, message: List[Dict[str, str]]) -> Any:
        """Agent invocation with retry"""
        import os
        from datetime import datetime

        # Create debug log file
        debug_log_path = "logs/agent_debug.log"
        os.makedirs(os.path.dirname(debug_log_path), exist_ok=True)

        def log_debug(msg: str):
            timestamp = datetime.now().isoformat()
            log_msg = f"[{timestamp}] {msg}\n"
            print(msg)  # Also print to console
            with open(debug_log_path, "a", encoding="utf-8") as f:
                f.write(log_msg)

        for attempt in range(1, self.max_retries + 1):
            try:
                # Apply rate limiting before making the request
                self._apply_rate_limiting()

                log_debug(f"DEBUG: Invoking agent with {len(message)} messages")

                # Log message content for debugging
                for i, msg in enumerate(message):
                    content_preview = msg.get('content', '')[:200] + '...' if len(msg.get('content', '')) > 200 else msg.get('content', '')
                    log_debug(f"Message {i}: role={msg.get('role')}, content_preview='{content_preview}'")

                # Log agent and model info
                log_debug(f"Agent type: {type(self.agent)}")
                log_debug(f"Model type: {type(self.model)}")
                log_debug(f"Model name: {getattr(self.model, 'model_name', 'unknown')}")

                try:
                    log_debug("Starting agent.ainvoke() call...")
                    start_time = datetime.now()

                    response = await asyncio.wait_for(
                        self.agent.ainvoke(
                            {"messages": message},
                            {"recursion_limit": 100}
                        ),
                        timeout=600.0  # 600 second timeout (10 minutes)
                    )

                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    log_debug(f"DEBUG: Agent response received in {duration:.2f}s, type: {type(response)}")

                    # Log response content
                    if hasattr(response, 'content'):
                        content_preview = response.content[:200] + '...' if len(response.content) > 200 else response.content
                        log_debug(f"Response content: '{content_preview}'")
                    elif hasattr(response, 'messages') and response.messages:
                        last_msg = response.messages[-1]
                        if hasattr(last_msg, 'content'):
                            content_preview = last_msg.content[:200] + '...' if len(last_msg.content) > 200 else last_msg.content
                            log_debug(f"Last message content: '{content_preview}'")

                except asyncio.TimeoutError:
                    log_debug("DEBUG: Agent invocation timed out after 600 seconds")
                    raise Exception("Model response timeout - agent not responding")

                # Also check additional_kwargs for tool_calls
                if hasattr(response, 'additional_kwargs') and response.additional_kwargs:
                    log_debug(f"Response additional_kwargs: {response.additional_kwargs}")
                    if 'tool_calls' in response.additional_kwargs:
                        # Already in standard format
                        log_debug("Tool calls found in standard format")
                        pass
                    elif 'function_call' in response.additional_kwargs:
                        # Convert function_call to tool_calls format
                        func_call = response.additional_kwargs['function_call']
                        if isinstance(func_call, dict):
                            tool_call = {
                                "id": f"call_{func_call.get('name', 'unknown')}",
                                "type": "function",
                                "function": {
                                    "name": func_call.get("name", ""),
                                    "arguments": func_call.get("arguments", "{}")
                                }
                            }
                            response.additional_kwargs['tool_calls'] = [tool_call]
                            # Remove old format
                            del response.additional_kwargs['function_call']
                            log_debug("Converted function_call to tool_calls format")

                # Fix for DeepSeek and other models that return tool call arguments as JSON strings
                # Parse string arguments into dictionaries
                if hasattr(response, 'tool_calls') and response.tool_calls:
                    log_debug(f"Checking {len(response.tool_calls)} tool calls for string arguments")
                    for i, tool_call in enumerate(response.tool_calls):
                        if hasattr(tool_call, 'args') and isinstance(tool_call.args, str):
                            try:
                                # Parse JSON string to dictionary
                                parsed_args = json.loads(tool_call.args)
                                tool_call.args = parsed_args
                                log_debug(f"Parsed tool call {i} arguments from JSON string to dict")
                            except json.JSONDecodeError as e:
                                log_debug(f"Warning: Failed to parse tool call {i} arguments as JSON: {e}")
                                # Leave as-is if parsing fails
                elif hasattr(response, 'messages') and response.messages:
                    # Check if tool calls are in the messages
                    for msg in response.messages:
                        if hasattr(msg, 'tool_calls') and msg.tool_calls:
                            log_debug(f"Checking {len(msg.tool_calls)} tool calls in message for string arguments")
                            for i, tool_call in enumerate(msg.tool_calls):
                                if hasattr(tool_call, 'args') and isinstance(tool_call.args, str):
                                    try:
                                        # Parse JSON string to dictionary
                                        parsed_args = json.loads(tool_call.args)
                                        tool_call.args = parsed_args
                                        log_debug(f"Parsed message tool call {i} arguments from JSON string to dict")
                                    except json.JSONDecodeError as e:
                                        log_debug(f"Warning: Failed to parse message tool call {i} arguments as JSON: {e}")
                                        # Leave as-is if parsing fails

                log_debug("Agent invocation successful")
                return response

            except Exception as e:
                log_debug(f"Attempt {attempt} failed: {str(e)}")
                log_debug(f"Error type: {type(e)}")
                log_debug(f"Error details: {e}")
                if attempt == self.max_retries:
                    log_debug("All retry attempts exhausted")
                    raise e
                retry_delay = self.base_delay * attempt
                log_debug(f"Retrying after {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
    
    async def run_trading_session(self, today_date: str) -> None:
        """
        Run single day trading session
        
        Args:
            today_date: Trading date
        """
        print(f"Starting trading session: {today_date}")
        
        # Set up logging
        log_file = self._setup_logging(today_date)
        write_config_value("LOG_FILE", log_file)
        # Update system prompt - modify based on available tools
        system_prompt = get_agent_system_prompt(today_date, self.signature, has_tools=bool(self.tools))
        self.agent = create_agent(
            self.model,
            tools=self.tools,
            system_prompt=system_prompt,
        )
        
        # Initial user query
        user_query = [{"role": "user", "content": f"Please analyze and update today's ({today_date}) positions."}]
        message = user_query.copy()
        
        # Log initial message
        self._log_message(log_file, user_query)
        
        # Trading loop
        current_step = 0
        while current_step < self.max_steps:
            current_step += 1
            print(f"Step {current_step}/{self.max_steps}")
            
            try:
                # Call agent
                response = await self._ainvoke_with_retry(message)

                # Extract agent response
                try:
                    agent_response = extract_conversation(response, "final")
                    if agent_response:
                        agent_response = agent_response.strip()
                    print(f"DEBUG: Agent response: {agent_response[:200]}...")
                except Exception as e:
                    print(f"Error extracting conversation: {e}")
                    print(f"Response type: {type(response)}")
                    if hasattr(response, 'messages'):
                        print(f"Messages: {response.messages}")
                    raise

                # Check stop signal
                if STOP_SIGNAL in agent_response:
                    print("Received stop signal, trading session ended")
                    print(agent_response)
                    self._log_message(log_file, [{"role": "assistant", "content": agent_response}])
                    break

                # Extract tool messages
                try:
                    tool_msgs = extract_tool_messages(response)
                    print(f"DEBUG: Extracted {len(tool_msgs)} tool messages")
                    tool_response = '\n'.join([msg.content for msg in tool_msgs])
                except Exception as e:
                    print(f"Error extracting tool messages: {e}")
                    raise

                # Prepare new messages
                new_messages = [
                    {"role": "assistant", "content": agent_response},
                    {"role": "user", "content": f'Tool results: {tool_response}'}
                ]

                # Add new messages
                message.extend(new_messages)

                # Log messages
                self._log_message(log_file, new_messages[0])
                self._log_message(log_file, new_messages[1])

            except Exception as e:
                print(f"Trading session error: {str(e)}")
                print(f"Error details: {e}")
                raise
        
        # Handle trading results
        await self._handle_trading_result(today_date)
    
    async def _handle_trading_result(self, today_date: str) -> None:
        """Handle trading results"""
        if_trade = get_config_value("IF_TRADE")
        if if_trade:
            write_config_value("IF_TRADE", False)
            print("Trading completed")
        else:
            print("No trading, maintaining positions")
            try:
                add_no_trade_record(today_date, self.signature)
            except NameError as e:
                print(f"NameError: {e}")
                raise
            write_config_value("IF_TRADE", False)
    
    def register_agent(self) -> None:
        """Register new agent, create initial positions"""
        # Check if position.jsonl file already exists
        if os.path.exists(self.position_file):
            print(f"Position file {self.position_file} already exists, skipping registration")
            return
        
        # Ensure directory structure exists
        position_dir = os.path.join(self.data_path, "position")
        if not os.path.exists(position_dir):
            os.makedirs(position_dir)
            print(f"Created position directory: {position_dir}")
        
        # Create initial positions
        init_position = {symbol: 0 for symbol in self.stock_symbols}
        init_position['CASH'] = self.initial_cash
        
        with open(self.position_file, "w") as f:  # Use "w" mode to ensure creating new file
            f.write(json.dumps({
                "date": self.init_date,
                "id": 0,
                "positions": init_position
            }) + "\n")
        
        print(f"Agent {self.signature} registration completed")
        print(f"Position file: {self.position_file}")
        print(f"Initial cash: {self.initial_cash:,.0f} VND")
        print(f"Number of stocks: {len(self.stock_symbols)}")
    
    def get_trading_dates(self, init_date: str, end_date: str) -> List[str]:
        """
        Get trading date list
        
        Args:
            init_date: Start date
            end_date: End date
            
        Returns:
            List of trading dates
        """
        # Parse init_date and end_date for later use
        try:
            init_date_obj = datetime.strptime(init_date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            init_date_obj = datetime.strptime(init_date, "%Y-%m-%d")
            
        try:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d")
        
        dates = []
        max_date = None
        
        if not os.path.exists(self.position_file):
            self.register_agent()
            max_date = init_date
        else:
            # Read existing position file, find latest date
            try:
                with open(self.position_file, "r") as f:
                    for line in f:
                        if line.strip():  # Skip empty lines
                            doc = json.loads(line)
                            current_date = doc.get('date') or doc.get('timestamp')
                            if current_date:  # Only process if date exists
                                if max_date is None:
                                    max_date = current_date
                                else:
                                    # Handle both date-only and datetime formats
                                    try:
                                        current_date_obj = datetime.strptime(current_date, "%Y-%m-%d %H:%M:%S")
                                    except ValueError:
                                        current_date_obj = datetime.strptime(current_date, "%Y-%m-%d")

                                    try:
                                        max_date_obj = datetime.strptime(max_date, "%Y-%m-%d %H:%M:%S")
                                    except ValueError:
                                        max_date_obj = datetime.strptime(max_date, "%Y-%m-%d")

                                    if current_date_obj > max_date_obj:
                                        max_date = current_date
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Warning: Error reading position file: {e}")
                print("Starting fresh from init_date")
                max_date = None
        
        # Parse dates
        try:
            init_date_obj = datetime.strptime(init_date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            init_date_obj = datetime.strptime(init_date, "%Y-%m-%d")

        try:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d")

        init_date_only = init_date_obj.date()
        end_date_only = end_date_obj.date()

        # Check if new dates need to be processed
        if max_date is None:
            # No previous data, start from init_date + 1
            trading_dates = []
            current_date = init_date_only + timedelta(days=1)

            while current_date <= end_date_only:
                if current_date.weekday() < 5:  # Weekdays
                    trading_dates.append(current_date.strftime("%Y-%m-%d"))
                current_date += timedelta(days=1)

            return trading_dates

        try:
            max_date_obj = datetime.strptime(max_date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            max_date_obj = datetime.strptime(max_date, "%Y-%m-%d")

        max_date_only = max_date_obj.date()

        if end_date_only < max_date_only:
            return []

        # Generate trading date list
        trading_dates = []
        current_date = max_date_only + timedelta(days=1)

        while current_date <= end_date_only:
            if current_date.weekday() < 5:  # Weekdays
                trading_dates.append(current_date.strftime("%Y-%m-%d"))
            current_date += timedelta(days=1)

        return trading_dates
    
    async def run_with_retry(self, today_date: str) -> None:
        """Run method with retry"""
        for attempt in range(1, self.max_retries + 1):
            try:
                print(f"Attempting to run {self.signature} - {today_date} (Attempt {attempt})")
                await self.run_trading_session(today_date)
                print(f"{self.signature} - {today_date} run successful")
                return
            except Exception as e:
                print(f"Attempt {attempt} failed: {str(e)}")
                if attempt == self.max_retries:
                    print(f"{self.signature} - {today_date} all retries failed")
                    raise
                else:
                    wait_time = self.base_delay * attempt
                    print(f"Waiting {wait_time} seconds before retry...")
                    await asyncio.sleep(wait_time)
    
    async def run_date_range(self, init_date: str, end_date: str) -> None:
        """
        Run all trading days in date range
        
        Args:
            init_date: Start date
            end_date: End date
        """
        print(f"Running date range: {init_date} to {end_date}")
        
        # Get trading date list
        trading_dates = self.get_trading_dates(init_date, end_date)
        
        if not trading_dates:
            print(f"No trading days to process")
            return
        
        print(f"Trading days to process: {trading_dates}")
        
        # Process each trading day
        for date in trading_dates:
            print(f"Processing {self.signature} - Date: {date}")
            
            # Set configuration
            write_config_value("TODAY_DATE", date)
            write_config_value("SIGNATURE", self.signature)
            
            try:
                await self.run_with_retry(date)
            except Exception as e:
                print(f"Error processing {self.signature} - Date: {date}")
                print(e)
                raise
        
        print(f"{self.signature} processing completed")
    
    def get_position_summary(self) -> Dict[str, Any]:
        """Get position summary"""
        if not os.path.exists(self.position_file):
            return {"error": "Position file does not exist"}
        
        positions = []
        with open(self.position_file, "r") as f:
            for line in f:
                positions.append(json.loads(line))
        
        if not positions:
            return {"error": "No position records"}
        
        latest_position = positions[-1]
        return {
            "signature": self.signature,
            "latest_date": latest_position.get("date"),
            "positions": latest_position.get("positions", {}),
            "total_records": len(positions),
            "currency": "VND",
            "cash_balance": latest_position.get("positions", {}).get("CASH", 0)
        }
    
    def __str__(self) -> str:
        return f"BaseAgent(signature='{self.signature}', basemodel='{self.basemodel}', stocks={len(self.stock_symbols)})"
    
    def __repr__(self) -> str:
        return self.__str__()
