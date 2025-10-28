"""
Base Agent Template for Multi-Agent System

This is your foundation for building all specialized agents in the system.
You'll extend this base class to implement specific agent behaviors.
"""

from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod
import logging
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    """Status codes for agent execution"""
    READY = "ready"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRY = "retry"


@dataclass
class AgentMessage:
    """Message structure for inter-agent communication"""
    sender: str
    recipient: str
    content: Dict[str, Any]
    message_type: str
    timestamp: str
    correlation_id: Optional[str] = None


@dataclass
class AgentResult:
    """Standardized result structure from agent execution"""
    agent_name: str
    status: AgentStatus
    data: Dict[str, Any]
    errors: List[str] = None
    processing_time: float = 0.0
    metadata: Dict[str, Any] = None


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the multi-agent system.
    
    This class provides common functionality and defines the interface
    that all agents must implement.
    """
    
    def __init__(self, name: str, description: str = ""):
        """
        Initialize the base agent.
        
        Args:
            name: Unique identifier for the agent
            description: Human-readable description of agent's purpose
        """
        self.name = name
        self.description = description
        self.status = AgentStatus.READY
        self.state = {}
        self.logger = logging.getLogger(f"{__name__}.{name}")
        
    @abstractmethod
    async def process(self, input_data: Dict[str, Any], context: Dict[str, Any]) -> AgentResult:
        """
        Main processing method that each agent must implement.
        
        Args:
            input_data: Input data for the agent to process
            context: Shared context from the orchestrator/coordinator
            
        Returns:
            AgentResult containing the processed data and status
        """
        pass
    
    @abstractmethod
    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """
        Validate that the input data meets the agent's requirements.
        
        Args:
            input_data: Input data to validate
            
        Returns:
            True if input is valid, False otherwise
        """
        pass
    
    def update_state(self, key: str, value: Any) -> None:
        """Update the agent's internal state"""
        self.state[key] = value
        self.logger.debug(f"State updated: {key} = {value}")
    
    def get_state(self, key: str, default: Any = None) -> Any:
        """Retrieve a value from the agent's internal state"""
        return self.state.get(key, default)
    
    def reset(self) -> None:
        """Reset the agent to its initial state"""
        self.state = {}
        self.status = AgentStatus.READY
        self.logger.info(f"Agent {self.name} reset to initial state")
    
    async def handle_error(self, error: Exception, context: Dict[str, Any]) -> AgentResult:
        """
        Default error handling method.
        
        Args:
            error: The exception that occurred
            context: Current execution context
            
        Returns:
            AgentResult with error information
        """
        self.logger.error(f"Error in agent {self.name}: {str(error)}")
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.FAILED,
            data={},
            errors=[str(error)],
            metadata={"context": context}
        )
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', status={self.status.value})"


class MockLLMClient:
    """
    Mock LLM client for testing purposes.
    You'll replace this with your actual LLM client (OpenAI, Anthropic, etc.).
    """
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """
        Mock generation method.
        
        Args:
            prompt: Input prompt for the LLM
            **kwargs: Additional parameters
            
        Returns:
            Mock response string
        """
        # This is a mock implementation
        # Replace this with your actual LLM calls
        return f"Mock LLM response for prompt: {prompt[:100]}..."
    
    async def extract_json(self, text: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Mock JSON extraction from text.
        
        Args:
            text: Input text to extract from
            schema: Expected JSON schema
            
        Returns:
            Mock extracted data
        """
        # This is a mock implementation
        # Implement your actual extraction logic here
        return {"mock_data": "extracted"}


# Example specialized agent implementation
class ExampleAgent(BaseAgent):
    """
    Example implementation showing you how to extend the BaseAgent class.
    Use this as a reference when building your agents!
    """
    
    def __init__(self):
        super().__init__(
            name="example_agent",
            description="Example agent showing base class usage"
        )
        self.llm_client = MockLLMClient()
    
    async def process(self, input_data: Dict[str, Any], context: Dict[str, Any]) -> AgentResult:
        """Process the input data"""
        try:
            # Validate input
            if not self.validate_input(input_data):
                return AgentResult(
                    agent_name=self.name,
                    status=AgentStatus.FAILED,
                    data={},
                    errors=["Invalid input data"]
                )
            
            # Update status
            self.status = AgentStatus.RUNNING
            
            # Perform processing (mock)
            result = await self.llm_client.generate("Process this data...")
            
            # Update status and return result
            self.status = AgentStatus.SUCCESS
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.SUCCESS,
                data={"processed": result},
                processing_time=1.0
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate input data"""
        return input_data is not None and isinstance(input_data, dict)


# TODO: Your agents to implement:
# 1. CoordinatorAgent - orchestrates the workflow
# 2. DataExtractorAgent - extracts financial metrics
# 3. SentimentAnalysisAgent - analyzes sentiment and tone
# 4. SummaryAgent - generates executive summary
#
# Tip: Start with the CoordinatorAgent, as it's the brain of your system!
