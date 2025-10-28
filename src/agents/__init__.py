"""
Multi-Agent System for Earnings Analysis

This package contains all the specialized agents you'll implement.
Import your agents here to make them easily accessible.
"""

from .base import BaseAgent, AgentResult, AgentStatus, AgentMessage

# Once you implement your agents, import them here:
# from .coordinator import CoordinatorAgent
# from .data_extractor import DataExtractorAgent
# from .sentiment import SentimentAnalysisAgent
# from .summary import SummaryAgent

__all__ = [
    'BaseAgent',
    'AgentResult', 
    'AgentStatus',
    'AgentMessage',
    # Add your agents to this list as you implement them:
    # 'CoordinatorAgent',
    # 'DataExtractorAgent',
    # 'SentimentAnalysisAgent',
    # 'SummaryAgent',
]
