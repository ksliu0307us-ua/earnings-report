"""
LangGraph Workflow for Multi-Agent Orchestration

This module defines the state graph that orchestrates the multi-agent system.
"""

from typing import Dict, Any, List, TypedDict
import logging
from datetime import datetime

from langgraph.graph import StateGraph, END

from ..agents import (
    CoordinatorAgent,
    DataExtractorAgent,
    SentimentAnalysisAgent,
    SummaryAgent
)

logger = logging.getLogger(__name__)


class AnalysisState(TypedDict):
    """
    State structure for the LangGraph workflow.
    This state is passed between nodes and accumulates results.
    """
    report_content: str
    metadata: Dict[str, Any]
    options: Dict[str, Any]
    workflow_steps: List[str]
    completed_steps: List[str]
    agent_results: Dict[str, Any]
    errors: List[str]
    final_result: Dict[str, Any]


def create_workflow(
    coordinator: CoordinatorAgent,
    data_extractor: DataExtractorAgent,
    sentiment_analyzer: SentimentAnalysisAgent,
    summary_generator: SummaryAgent
) -> StateGraph:
    """
    Create and compile the LangGraph workflow.
    
    Args:
        coordinator: Coordinator agent instance
        data_extractor: Data extraction agent instance
        sentiment_analyzer: Sentiment analysis agent instance
        summary_generator: Summary generation agent instance
        
    Returns:
        Compiled LangGraph workflow
    """
    
    # Initialize the state graph
    workflow = StateGraph(AnalysisState)
    
    # Add nodes for each agent (using async wrapper)
    async def coordinator_wrapper(state):
        return await coordinator_node(state, coordinator)
    
    async def data_extractor_wrapper(state):
        return await data_extractor_node(state, data_extractor)
    
    async def sentiment_wrapper(state):
        return await sentiment_node(state, sentiment_analyzer)
    
    async def summary_wrapper(state):
        return await summary_node(state, summary_generator)
    
    workflow.add_node("coordinator", coordinator_wrapper)
    workflow.add_node("data_extractor", data_extractor_wrapper)
    workflow.add_node("sentiment_analyzer", sentiment_wrapper)
    workflow.add_node("summary_generator", summary_wrapper)
    
    # Set entry point
    workflow.set_entry_point("coordinator")
    
    # Define edges
    workflow.add_edge("coordinator", "data_extractor")
    workflow.add_edge("data_extractor", "sentiment_analyzer")
    workflow.add_edge("sentiment_analyzer", "summary_generator")
    workflow.add_edge("summary_generator", END)
    
    # Compile the workflow
    compiled_workflow = workflow.compile()
    
    logger.info("LangGraph workflow created and compiled successfully")
    return compiled_workflow


async def coordinator_node(state: AnalysisState, agent: CoordinatorAgent) -> AnalysisState:
    """
    Coordinator node that initializes the workflow.
    """
    try:
        logger.info("Coordinator agent processing...")
        
        input_data = {
            "report_content": state.get("report_content", ""),
            "options": state.get("options", {})
        }
        
        result = await agent.process(input_data, {})
        
        if result.status.value == "success":
            # Update state with coordinator results
            new_state = dict(state)
            new_state.update(result.data)
            new_state.setdefault("completed_steps", []).append("coordinator")
            new_state.setdefault("agent_results", {})["coordinator"] = {
                "status": result.status.value,
                "data": result.data,
                "processing_time": result.processing_time
            }
            return new_state
        else:
            # Handle failure
            new_state = dict(state)
            new_state.setdefault("errors", []).extend(result.errors or [])
            return new_state
            
    except Exception as e:
        logger.error(f"Coordinator node error: {e}")
        new_state = dict(state)
        new_state.setdefault("errors", []).append(str(e))
        return new_state


async def data_extractor_node(state: AnalysisState, agent: DataExtractorAgent) -> AnalysisState:
    """
    Data extraction node.
    """
    try:
        logger.info("Data extraction agent processing...")
        
        input_data = {
            "report_content": state.get("report_content", "")
        }
        
        result = await agent.process(input_data, state)
        
        if result.status.value == "success":
            new_state = dict(state)
            new_state.setdefault("completed_steps", []).append("data_extraction")
            new_state.setdefault("agent_results", {})["data_extractor"] = {
                "status": result.status.value,
                "data": result.data,
                "processing_time": result.processing_time
            }
            return new_state
        else:
            new_state = dict(state)
            new_state.setdefault("errors", []).extend(result.errors or [])
            return new_state
            
    except Exception as e:
        logger.error(f"Data extractor node error: {e}")
        new_state = dict(state)
        new_state.setdefault("errors", []).append(str(e))
        return new_state


async def sentiment_node(state: AnalysisState, agent: SentimentAnalysisAgent) -> AnalysisState:
    """
    Sentiment analysis node.
    """
    try:
        logger.info("Sentiment analysis agent processing...")
        
        input_data = {
            "report_content": state.get("report_content", "")
        }
        
        result = await agent.process(input_data, state)
        
        if result.status.value == "success":
            new_state = dict(state)
            new_state.setdefault("completed_steps", []).append("sentiment_analysis")
            new_state.setdefault("agent_results", {})["sentiment_analyzer"] = {
                "status": result.status.value,
                "data": result.data,
                "processing_time": result.processing_time
            }
            return new_state
        else:
            new_state = dict(state)
            new_state.setdefault("errors", []).extend(result.errors or [])
            return new_state
            
    except Exception as e:
        logger.error(f"Sentiment node error: {e}")
        new_state = dict(state)
        new_state.setdefault("errors", []).append(str(e))
        return new_state


async def summary_node(state: AnalysisState, agent: SummaryAgent) -> AnalysisState:
    """
    Summary generation node.
    """
    try:
        logger.info("Summary generation agent processing...")
        
        input_data = {
            "agent_results": state.get("agent_results", {}),
            "metadata": state.get("metadata", {})
        }
        
        result = await agent.process(input_data, state)
        
        if result.status.value == "success":
            new_state = dict(state)
            new_state.setdefault("completed_steps", []).append("summary_generation")
            new_state.setdefault("agent_results", {})["summary_generator"] = {
                "status": result.status.value,
                "data": result.data,
                "processing_time": result.processing_time
            }
            new_state["final_result"] = result.data
            return new_state
        else:
            new_state = dict(state)
            new_state.setdefault("errors", []).extend(result.errors or [])
            return new_state
            
    except Exception as e:
        logger.error(f"Summary node error: {e}")
        new_state = dict(state)
        new_state.setdefault("errors", []).append(str(e))
        return new_state

