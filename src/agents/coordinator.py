"""
Coordinator Agent

Manages the overall workflow, routes tasks to appropriate agents,
and handles state management between agents.
"""

from typing import Dict, Any, List
import logging
from datetime import datetime
import os

from .base import BaseAgent, AgentResult, AgentStatus
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class CoordinatorAgent(BaseAgent):
    """
    Coordinator agent that manages workflow and routing.
    """
    
    def __init__(self, llm_model: str = "gpt-4o-mini", temperature: float = 0.1):
        super().__init__(
            name="coordinator",
            description="Manages workflow and routes tasks to appropriate agents"
        )
        
        # Initialize LLM client
        # ChatOpenAI automatically picks up OPENAI_API_KEY from environment
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not found in environment. Using mock mode.")
            logger.debug(f"Available env vars with 'OPENAI': {[k for k in os.environ.keys() if 'OPENAI' in k.upper()]}")
            self.llm = None
        else:
            logger.info(f"Found OPENAI_API_KEY (length: {len(api_key)}). Initializing LLM with model: {llm_model}")
            self.llm = ChatOpenAI(
                model=llm_model,
                temperature=temperature
                # api_key is automatically read from OPENAI_API_KEY env var
            )
        
        self.max_retries = 3
        
    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate that input contains report content"""
        return (
            input_data is not None 
            and isinstance(input_data, dict)
            and "report_content" in input_data
        )
    
    async def process(self, input_data: Dict[str, Any], context: Dict[str, Any]) -> AgentResult:
        """
        Coordinate the workflow by:
        1. Validating input
        2. Determining workflow steps
        3. Preparing initial state
        """
        start_time = datetime.now()
        
        try:
            if not self.validate_input(input_data):
                return AgentResult(
                    agent_name=self.name,
                    status=AgentStatus.FAILED,
                    data={},
                    errors=["Invalid input: missing report_content"]
                )
            
            self.status = AgentStatus.RUNNING
            
            report_content = input_data.get("report_content", "")
            options = input_data.get("options", {})
            
            # Extract basic metadata from report
            metadata = await self._extract_metadata(report_content)
            
            # Prepare workflow state
            workflow_state = {
                "report_content": report_content,
                "metadata": metadata,
                "options": options,
                "workflow_steps": [
                    "data_extraction",
                    "sentiment_analysis",
                    "summary_generation"
                ],
                "completed_steps": [],
                "agent_results": {},
                "errors": []
            }
            
            processing_time = (datetime.now() - start_time).total_seconds()
            self.status = AgentStatus.SUCCESS
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.SUCCESS,
                data=workflow_state,
                processing_time=processing_time,
                metadata={"metadata_extracted": metadata}
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _extract_metadata(self, report_content: str) -> Dict[str, Any]:
        """Extract basic metadata like company name and period"""
        if not self.llm:
            # Mock extraction if no LLM available
            return {
                "company": "TechCorp International",
                "period": "Q3 2024",
                "extraction_method": "mock"
            }
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", "You are a financial document parser. Extract the company name and reporting period from the earnings report. Return only a JSON object with 'company' and 'period' fields."),
                ("human", "Extract metadata from this earnings report:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content[:2000]})
            
            # Parse response (simple extraction)
            text = response.content if hasattr(response, 'content') else str(response)
            # Try to extract JSON from response
            import json
            import re
            
            # Look for JSON in the response
            json_match = re.search(r'\{[^}]+\}', text)
            if json_match:
                metadata = json.loads(json_match.group())
            else:
                # Fallback: simple extraction
                metadata = {
                    "company": "Unknown",
                    "period": "Unknown"
                }
            
            return metadata
            
        except Exception as e:
            logger.warning(f"Metadata extraction failed: {e}, using fallback")
            return {
                "company": "Unknown",
                "period": "Unknown",
                "extraction_error": str(e)
            }
    
    def should_retry(self, result: AgentResult) -> bool:
        """Determine if an agent task should be retried"""
        return (
            result.status == AgentStatus.FAILED 
            and len(result.errors) > 0
            and self.get_state("retry_count", 0) < self.max_retries
        )

