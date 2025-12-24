"""
Sentiment Analysis Agent

Analyzes management commentary tone, identifies positive/negative indicators,
and flags risk factors mentioned in the earnings report.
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


class SentimentAnalysisAgent(BaseAgent):
    """
    Agent specialized in analyzing sentiment and tone from management commentary.
    """
    
    def __init__(self, llm_model: str = "gpt-4o-mini", temperature: float = 0.2):
        super().__init__(
            name="sentiment_analyzer",
            description="Analyzes sentiment, tone, and risk factors from commentary"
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
        Analyze sentiment from management commentary and identify risk factors.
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
            
            # Analyze overall sentiment
            sentiment_analysis = await self._analyze_sentiment(report_content)
            
            # Extract positive indicators
            positive_indicators = await self._extract_positive_indicators(report_content)
            
            # Extract negative indicators
            negative_indicators = await self._extract_negative_indicators(report_content)
            
            # Extract risk factors
            risk_factors = await self._extract_risk_factors(report_content)
            
            analysis_result = {
                "overall_sentiment": sentiment_analysis.get("sentiment", "neutral"),
                "confidence": sentiment_analysis.get("confidence", 0.5),
                "management_tone": sentiment_analysis.get("tone", "neutral"),
                "key_positive_indicators": positive_indicators,
                "key_negative_indicators": negative_indicators,
                "risk_factors_identified": risk_factors
            }
            
            processing_time = (datetime.now() - start_time).total_seconds()
            self.status = AgentStatus.SUCCESS
            
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.SUCCESS,
                data=analysis_result,
                processing_time=processing_time
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _analyze_sentiment(self, report_content: str) -> Dict[str, Any]:
        """Analyze overall sentiment and management tone"""
        if not self.llm:
            return self._mock_analyze_sentiment(report_content)
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a financial sentiment analyst. Analyze the overall sentiment and management tone from the earnings report.

Return a JSON object with:
- sentiment: "positive", "negative", or "neutral"
- confidence: decimal between 0 and 1
- tone: descriptive string like "optimistic_cautious", "bullish", "concerned", etc."""),
                ("human", "Analyze sentiment from:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            sentiment = self._parse_json_response(text)
            
            # Ensure defaults
            if "sentiment" not in sentiment:
                sentiment["sentiment"] = "neutral"
            if "confidence" not in sentiment:
                sentiment["confidence"] = 0.5
            if "tone" not in sentiment:
                sentiment["tone"] = "neutral"
            
            return sentiment
            
        except Exception as e:
            logger.warning(f"Sentiment analysis failed: {e}")
            return {"sentiment": "neutral", "confidence": 0.5, "tone": "neutral"}
    
    async def _extract_positive_indicators(self, report_content: str) -> List[str]:
        """Extract positive indicators from the report"""
        if not self.llm:
            return self._mock_positive_indicators()
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Extract key positive indicators from the earnings report. Return a JSON array of strings, each describing a positive indicator mentioned in management commentary."""),
                ("human", "Extract positive indicators:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            indicators = self._parse_json_array(text)
            
            return indicators if isinstance(indicators, list) else []
            
        except Exception as e:
            logger.warning(f"Positive indicator extraction failed: {e}")
            return []
    
    async def _extract_negative_indicators(self, report_content: str) -> List[str]:
        """Extract negative indicators from the report"""
        if not self.llm:
            return self._mock_negative_indicators()
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Extract key negative indicators or concerns from the earnings report. Return a JSON array of strings."""),
                ("human", "Extract negative indicators:\n\n{report}")
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({"report": report_content})
            
            text = response.content if hasattr(response, 'content') else str(response)
            indicators = self._parse_json_array(text)
            
            return indicators if isinstance(indicators, list) else []
            
        except Exception as e:
            logger.warning(f"Negative indicator extraction failed: {e}")
            return []
    
    async def _extract_risk_factors(self, report_content: str) -> List[str]:
        """Extract risk factors mentioned in the report"""
        if not self.llm:
            return self._mock_risk_factors()
        
        try:
            # Look for explicit risk factors section
            risk_section_match = re.search(
                r'RISK FACTORS?[:\s]*(.*?)(?=\n\n[A-Z]|\Z)',
                report_content,
                re.IGNORECASE | re.DOTALL
            )
            
            if risk_section_match:
                risk_text = risk_section_match.group(1)
                
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """Extract risk factors as a JSON array of strings. Each string should be a concise description of a risk factor."""),
                    ("human", "Extract risk factors:\n\n{risk_text}")
                ])
                
                chain = prompt | self.llm
                response = await chain.ainvoke({"risk_text": risk_text})
                
                text = response.content if hasattr(response, 'content') else str(response)
                risks = self._parse_json_array(text)
                
                return risks if isinstance(risks, list) else []
            
            return []
            
        except Exception as e:
            logger.warning(f"Risk factor extraction failed: {e}")
            return []
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON object from response"""
        try:
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        return {}
    
    def _parse_json_array(self, text: str) -> List[str]:
        """Parse JSON array from response"""
        try:
            array_match = re.search(r'\[.*\]', text, re.DOTALL)
            if array_match:
                return json.loads(array_match.group())
        except json.JSONDecodeError:
            pass
        return []
    
    def _mock_analyze_sentiment(self, report_content: str) -> Dict[str, Any]:
        """Mock sentiment analysis"""
        return {
            "sentiment": "positive",
            "confidence": 0.85,
            "tone": "optimistic_cautious"
        }
    
    def _mock_positive_indicators(self) -> List[str]:
        """Mock positive indicators"""
        return [
            "exceeded expectations across all key metrics",
            "remarkable strength in cloud services",
            "unprecedented demand for AI solutions",
            "strong balance sheet and cash generation"
        ]
    
    def _mock_negative_indicators(self) -> List[str]:
        """Mock negative indicators"""
        return [
            "hardware division revenue decline",
            "potential market saturation concerns",
            "macroeconomic uncertainties"
        ]
    
    def _mock_risk_factors(self) -> List[str]:
        """Mock risk factors"""
        return [
            "increasing cloud market competition",
            "regulatory scrutiny",
            "foreign exchange volatility",
            "potential economic slowdown",
            "cybersecurity threats"
        ]

