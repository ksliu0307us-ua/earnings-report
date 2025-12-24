"""
Data Extraction Agent

Extracts key financial metrics from earnings reports including:
- Revenue, profit, EPS
- Year-over-year changes
- Segment performance
- Forward guidance
"""

from typing import Dict, Any, List
import logging
from datetime import datetime
import os
import json
import re

from .base import BaseAgent, AgentResult, AgentStatus
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class DataExtractorAgent(BaseAgent):
    """
    Agent specialized in extracting structured financial data from earnings reports.
    """
    
    def __init__(self, llm_model: str = "gpt-4o-mini", temperature: float = 0.0):
        super().__init__(
            name="data_extractor",
            description="Extracts key financial metrics and structures data"
        )
        
        # ChatOpenAI automatically picks up OPENAI_API_KEY from environment
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not found in environment. Using mock mode.")
            self.llm = None
        else:
            logger.info(f"Initializing LLM with model: {llm_model}")
            self.llm = ChatOpenAI(
                model=llm_model,
                temperature=temperature
                # api_key is automatically read from OPENAI_API_KEY env var
            )
    
    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate that input contains report content"""
        return (
            input_data is not None
            and isinstance(input_data, dict)
            and "report_content" in input_data
        )
    
    async def process(self, input_data: Dict[str, Any], context: Dict[str, Any]) -> AgentResult:
        """
        Extract financial metrics from the earnings report.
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
            
            # Extract financial metrics
            financial_metrics = await self._extract_financial_metrics(report_content)
            
            # Extract segment performance
            segment_performance = await self._extract_segment_performance(report_content)
            
            # Extract forward guidance
            forward_guidance = await self._extract_forward_guidance(report_content)
            
            # Extract capital allocation
            capital_allocation = await self._extract_capital_allocation(report_content)
            
            extracted_data = {
                "financial_metrics": financial_metrics,
                "segment_performance": segment_performance,
                "forward_guidance": forward_guidance,
                "capital_allocation": capital_allocation
            }
            
            processing_time = (datetime.now() - start_time).total_seconds()
            self.status = AgentStatus.SUCCESS
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.SUCCESS,
                data=extracted_data,
                processing_time=processing_time
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _extract_financial_metrics(self, report_content: str) -> Dict[str, Any]:
        """Extract main financial metrics"""
        if not self.llm:
            return self._mock_extract_financial_metrics(report_content)
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a financial data extraction specialist. Extract key financial metrics from the earnings report.
                
Return a JSON object with the following structure:
{{
  "revenue": {{"value": number, "unit": "billion USD", "yoy_change": decimal, "trend": "positive/negative/neutral"}},
  "net_income": {{"value": number, "unit": "billion USD", "yoy_change": decimal, "trend": "positive/negative/neutral"}},
  "eps": {{"value": number, "analyst_estimate": number or null, "beat_estimate": boolean or null}},
  "operating_margin": {{"current": decimal, "previous": decimal or null, "trend": "improving/declining/stable"}},
  "free_cash_flow": {{"value": number, "unit": "billion USD", "yoy_change": decimal}}
}}

Extract only the data that is explicitly mentioned. Use null for missing values."""),
                ("human", "Extract financial metrics from:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            metrics = self._parse_json_response(text)
            
            return metrics
            
        except Exception as e:
            logger.warning(f"LLM extraction failed: {e}, using regex fallback")
            return self._regex_extract_financial_metrics(report_content)
    
    async def _extract_segment_performance(self, report_content: str) -> Dict[str, Any]:
        """Extract segment performance data"""
        if not self.llm:
            return self._mock_extract_segment_performance(report_content)
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Extract segment performance data. Return JSON with segments as keys, each containing:
- revenue: number
- growth_rate: decimal (year-over-year)
- operating_margin: decimal (if mentioned)
- metrics: object with additional segment-specific metrics
- highlights: array of strings
- notes: string"""),
                ("human", "Extract segment performance:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            segments = self._parse_json_response(text)
            
            return segments
            
        except Exception as e:
            logger.warning(f"Segment extraction failed: {e}")
            return {}
    
    async def _extract_forward_guidance(self, report_content: str) -> Dict[str, Any]:
        """Extract forward guidance"""
        if not self.llm:
            return self._mock_extract_forward_guidance(report_content)
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Extract forward guidance. Return JSON with:
- q4_2024: {{"revenue_range": [min, max], "eps_range": [min, max]}}
- full_year_growth: [min, max] as decimals"""),
                ("human", "Extract forward guidance:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            guidance = self._parse_json_response(text)
            
            return guidance
            
        except Exception as e:
            logger.warning(f"Guidance extraction failed: {e}")
            return {}
    
    async def _extract_capital_allocation(self, report_content: str) -> Dict[str, Any]:
        """Extract capital allocation information"""
        if not self.llm:
            return self._mock_extract_capital_allocation(report_content)
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Extract capital allocation data. Return JSON with:
- share_buyback: number in billions
- dividend_per_share: number
- dividend_increase: decimal (percentage increase)
- acquisition_budget: number in billions
- rd_target_percentage: decimal"""),
                ("human", "Extract capital allocation:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            allocation = self._parse_json_response(text)
            
            return allocation
            
        except Exception as e:
            logger.warning(f"Capital allocation extraction failed: {e}")
            return {}
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from LLM response"""
        try:
            # Try to find JSON in the response
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        
        # Fallback: return empty dict
        return {}
    
    def _regex_extract_financial_metrics(self, report_content: str) -> Dict[str, Any]:
        """Fallback regex-based extraction"""
        metrics = {}
        
        # Extract revenue
        revenue_match = re.search(r'Revenue[:\s]+[\$]?([\d.]+)\s*billion', report_content, re.IGNORECASE)
        if revenue_match:
            metrics["revenue"] = {
                "value": float(revenue_match.group(1)),
                "unit": "billion USD",
                "yoy_change": None,
                "trend": "positive"
            }
        
        # Extract net income
        income_match = re.search(r'Net Income[:\s]+[\$]?([\d.]+)\s*billion', report_content, re.IGNORECASE)
        if income_match:
            metrics["net_income"] = {
                "value": float(income_match.group(1)),
                "unit": "billion USD",
                "yoy_change": None,
                "trend": "positive"
            }
        
        return metrics
    
    def _mock_extract_financial_metrics(self, report_content: str) -> Dict[str, Any]:
        """Mock extraction for testing"""
        return {
            "revenue": {"value": 15.2, "unit": "billion USD", "yoy_change": 0.12, "trend": "positive"},
            "net_income": {"value": 3.8, "unit": "billion USD", "yoy_change": 0.18, "trend": "positive"},
            "eps": {"value": 4.52, "analyst_estimate": 4.30, "beat_estimate": True},
            "operating_margin": {"current": 0.285, "previous": 0.262, "trend": "improving"},
            "free_cash_flow": {"value": 4.1, "unit": "billion USD", "yoy_change": 0.22}
        }
    
    def _mock_extract_segment_performance(self, report_content: str) -> Dict[str, Any]:
        """Mock segment extraction"""
        return {
            "cloud_services": {
                "revenue": 6.8,
                "growth_rate": 0.35,
                "operating_margin": 0.42,
                "metrics": {"new_customers": 2000, "retention_rate": 0.985}
            },
            "software_products": {
                "revenue": 5.1,
                "growth_rate": 0.08,
                "highlights": ["enterprise security suite performance"]
            },
            "hardware": {
                "revenue": 3.3,
                "growth_rate": -0.02,
                "notes": "margin improvement despite revenue decline"
            }
        }
    
    def _mock_extract_forward_guidance(self, report_content: str) -> Dict[str, Any]:
        """Mock guidance extraction"""
        return {
            "q4_2024": {
                "revenue_range": [16.0, 16.5],
                "eps_range": [4.70, 4.85]
            },
            "full_year_growth": [0.14, 0.15]
        }
    
    def _mock_extract_capital_allocation(self, report_content: str) -> Dict[str, Any]:
        """Mock capital allocation extraction"""
        return {
            "share_buyback": 5.0,
            "dividend_per_share": 0.88,
            "dividend_increase": 0.10,
            "acquisition_budget": 2.0,
            "rd_target_percentage": 0.15
        }

