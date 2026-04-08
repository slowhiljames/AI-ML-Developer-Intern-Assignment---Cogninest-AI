import os
from dotenv import load_dotenv
from vanna import Agent, AgentConfig
from vanna.core.registry import ToolRegistry
from vanna.core.user.models import User
from vanna.core.user.resolver import UserResolver, RequestContext
from vanna.integrations.google import GeminiLlmService
from vanna.integrations.sqlite import SqliteRunner
from vanna.tools.run_sql import RunSqlTool
from vanna.tools.visualize_data import VisualizeDataTool
from vanna.tools.agent_memory import SaveQuestionToolArgsTool, SearchSavedCorrectToolUsesTool
from vanna.integrations.local.agent_memory import DemoAgentMemory
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()


class LocalUserResolver(UserResolver):
    async def resolve_user(self, request_context: RequestContext):
        return User(
            id="local-user",
            username="local-user",
            group_memberships=["admin", "user"],
        )


# Initialize LLM Service
try:
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.warning("GOOGLE_API_KEY not found in environment")
    llm = GeminiLlmService(api_key=api_key)
    logger.info("✓ GeminiLlmService initialized")
except Exception as e:
    logger.error(f"Failed to initialize GeminiLlmService: {str(e)}")
    raise

# Initialize Database Runner
try:
    db = SqliteRunner(database_path="clinic.db")
    logger.info("✓ SqliteRunner initialized for clinic.db")
except Exception as e:
    logger.error(f"Failed to initialize SqliteRunner: {str(e)}")
    raise

# Initialize Tool Registry and register all required tools
try:
    registry = ToolRegistry()
    registry.register_local_tool(RunSqlTool(db), [])
    registry.register_local_tool(VisualizeDataTool(), [])
    registry.register_local_tool(SaveQuestionToolArgsTool(), [])
    registry.register_local_tool(SearchSavedCorrectToolUsesTool(), [])
    logger.info("✓ All tools registered in ToolRegistry")
except Exception as e:
    logger.error(f"Failed to initialize ToolRegistry: {str(e)}")
    raise

# Initialize Memory
try:
    memory = DemoAgentMemory()
    logger.info("✓ DemoAgentMemory initialized")
except Exception as e:
    logger.error(f"Failed to initialize DemoAgentMemory: {str(e)}")
    raise

# Initialize UserResolver
try:
    user_resolver = LocalUserResolver()
    logger.info("✓ LocalUserResolver initialized")
except Exception as e:
    logger.error(f"Failed to initialize LocalUserResolver: {str(e)}")
    raise

# Create Agent with all components
try:
    agent = Agent(
        llm_service=llm,
        tool_registry=registry,
        user_resolver=user_resolver,
        agent_memory=memory,
        config=AgentConfig(),
    )
    logger.info("✓ Vanna 2.0 Agent initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Agent: {str(e)}")
    raise


def get_agent():
    """Get the initialized Vanna Agent"""
    return agent