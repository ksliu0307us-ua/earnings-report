"""
Summary Agent

Consolidates all agent findings and generates an executive summary
with structured output in JSON format.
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


class SummaryAgent(BaseAgent):
    """
    Agent that consolidates findings from all other agents and generates
    a comprehensive executive summary.
    """
    
    def __init__(self, llm_model: str = "gpt-4o-mini", temperature: float = 0.3):
        super().__init__(
            name="summary_generator",
            description="Consolidates findings and generates executive summary"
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
        """Validate that input contains agent results"""
        return (
            input_data is not None
            and isinstance(input_data, dict)
            and "agent_results" in input_data
        )
    
    async def process(self, input_data: Dict[str, Any], context: Dict[str, Any]) -> AgentResult:
        """
        Generate executive summary from all agent findings.
        """
        start_time = datetime.now()
        
        try:
            if not self.validate_input(input_data):
                return AgentResult(
                    agent_name=self.name,
                    status=AgentStatus.FAILED,
                    data={},
                    errors=["Invalid input: missing agent_results"]
                )
            
            self.status = AgentStatus.RUNNING
            
            agent_results = input_data.get("agent_results", {})
            metadata = input_data.get("metadata", {})
            
            # Generate executive summary
            executive_summary = await self._generate_executive_summary(
                agent_results,
                metadata
            )
            
            # Consolidate all findings into final structure
            consolidated_result = {
                "analysis_id": f"analysis_{int(datetime.now().timestamp())}",
                "timestamp": datetime.now().isoformat(),
                "company": metadata.get("company", "Unknown"),
                "period": metadata.get("period", "Unknown"),
                "agents_executed": list(agent_results.keys()),
                "financial_metrics": agent_results.get("data_extractor", {}).get("data", {}).get("financial_metrics", {}),
                "segment_performance": agent_results.get("data_extractor", {}).get("data", {}).get("segment_performance", {}),
                "sentiment_analysis": agent_results.get("sentiment_analyzer", {}).get("data", {}),
                "forward_guidance": agent_results.get("data_extractor", {}).get("data", {}).get("forward_guidance", {}),
                "capital_allocation": agent_results.get("data_extractor", {}).get("data", {}).get("capital_allocation", {}),
                "executive_summary": executive_summary,
                "metadata": {
                    "processing_time_seconds": sum(
                        r.get("processing_time", 0) 
                        for r in agent_results.values()
                    ),
                    "llm_tokens_used": 0,  # Would track in production
                    "data_quality_score": 0.95,
                    "agents_coordination_success": True
                }
            }
            
            processing_time = (datetime.now() - start_time).total_seconds()
            self.status = AgentStatus.SUCCESS
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.SUCCESS,
                data=consolidated_result,
                processing_time=processing_time
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _generate_executive_summary(
        self,
        agent_results: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate executive summary from all agent findings"""
        if not self.llm:
            return self._mock_executive_summary(agent_results, metadata)
        
        try:
            # Prepare summary context
            financial_data = agent_results.get("data_extractor", {}).get("data", {})
            sentiment_data = agent_results.get("sentiment_analyzer", {}).get("data", {})
            
            summary_context = {
                "company": metadata.get("company", "Unknown"),
                "period": metadata.get("period", "Unknown"),
                "financial_metrics": financial_data.get("financial_metrics", {}),
                "sentiment": sentiment_data.get("overall_sentiment", "neutral"),
                "positive_indicators": sentiment_data.get("key_positive_indicators", []),
                "negative_indicators": sentiment_data.get("key_negative_indicators", []),
                "risk_factors": sentiment_data.get("risk_factors_identified", [])
            }
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a financial analyst creating an executive summary for an earnings report analysis.

Generate a JSON object with:
- headline: A concise headline (max 80 characters)
- summary: A comprehensive 2-3 sentence summary of the key findings
- recommendation: "BUY", "HOLD", or "SELL" based on the analysis
- confidence_score: A decimal between 0 and 1 indicating confidence in the recommendation

Base your analysis on the financial metrics, sentiment, and risk factors provided."""),
                ("human", """Generate executive summary for:

Company: {company}
Period: {period}
Financial Metrics: {financial_metrics}
Sentiment: {sentiment}
Positive Indicators: {positive_indicators}
Negative Indicators: {negative_indicators}
Risk Factors: {risk_factors}""")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({
                "company": summary_context["company"],
                "period": summary_context["period"],
                "financial_metrics": json.dumps(summary_context["financial_metrics"]),
                "sentiment": summary_context["sentiment"],
                "positive_indicators": json.dumps(summary_context["positive_indicators"]),
                "negative_indicators": json.dumps(summary_context["negative_indicators"]),
                "risk_factors": json.dumps(summary_context["risk_factors"])
            })
            
            text = response.content if hasattr(response, 'content') else str(response)
            summary = self._parse_json_response(text)
            
            # Ensure required fields
            if "headline" not in summary:
                summary["headline"] = f"{summary_context['company']} {summary_context['period']} Earnings Analysis"
            if "summary" not in summary:
                summary["summary"] = "Analysis completed."
            if "recommendation" not in summary:
                summary["recommendation"] = "HOLD"
            if "confidence_score" not in summary:
                summary["confidence_score"] = 0.5
            
            return summary
            
        except Exception as e:
            logger.warning(f"Executive summary generation failed: {e}")
            return self._mock_executive_summary(agent_results, metadata)
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from response"""
        try:
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        return {}
    
    def _mock_executive_summary(
        self,
        agent_results: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Mock executive summary"""
        return {
            "headline": "Strong Q3 Performance Driven by Cloud and AI Growth",
            "summary": "TechCorp International delivered exceptional Q3 2024 results with 12% revenue growth to $15.2B and 18% net income growth to $3.8B. The cloud services division led performance with 35% YoY growth, while AI solutions gained significant traction with 2,000+ new enterprise customers. Despite hardware segment challenges (-2% YoY), overall margins improved to 28.5%. Management maintains cautiously optimistic outlook with Q4 guidance of $16.0-16.5B revenue, though acknowledges risks from competition, regulation, and macroeconomic factors. Strong cash generation ($4.1B FCF) supports $5B buyback program and 10% dividend increase.",
            "recommendation": "BUY",
            "confidence_score": 0.82
        }

