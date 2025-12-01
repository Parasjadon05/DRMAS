"""Google Gemini AI integration tool using Google ADK BaseTool."""

import os
from typing import Dict, Any, Optional, List
import google.generativeai as genai
from dotenv import load_dotenv
import structlog

load_dotenv()
logger = structlog.get_logger()

# Use Google ADK's BaseTool if available
try:
    from google.adk.tools import BaseTool as ADKBaseTool
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    ADKBaseTool = object


class GeminiTool(ADKBaseTool if ADK_AVAILABLE else object):
    """Tool for interacting with Google Gemini AI using Google ADK BaseTool."""
    
    if ADK_AVAILABLE:
        name = "gemini_ai"
        description = "Generate intelligent text, reports, and analysis using Google Gemini AI"

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-1.5-flash"):
        """
        Initialize Gemini tool using Google ADK BaseTool.

        Args:
            api_key: Google AI API key (defaults to env variable)
            model_name: Gemini model name (default: gemini-1.5-flash)
        """
        self.api_key = api_key or os.getenv("GOOGLE_AI_API_KEY")
        self.model_name = model_name
        
        if ADK_AVAILABLE:
            super().__init__(
                name="gemini_ai",
                description="Generate intelligent text, reports, and analysis using Google Gemini AI"
            )
        
        self.logger = logger.bind(component="gemini_tool")
        
        if not self.api_key:
            raise ValueError(
                "GOOGLE_AI_API_KEY not configured. Please set it in your .env file.\n"
                "Get a free API key at https://aistudio.google.com/app/apikey"
            )
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)

    async def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text using Gemini.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text
        """
        try:
            generation_config = {
                "temperature": temperature,
            }
            if max_tokens:
                generation_config["max_output_tokens"] = max_tokens

            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
            )

            generated_text = response.text
            self.logger.info("gemini_text_generated", prompt_length=len(prompt), response_length=len(generated_text))
            return generated_text

        except Exception as e:
            self.logger.error("gemini_generation_failed", error=str(e))
            raise ValueError(f"Gemini API error: {str(e)}") from e

    async def generate_report(
        self,
        context: Dict[str, Any],
        report_type: str = "disaster_report",
    ) -> str:
        """
        Generate a disaster report using Gemini.

        Args:
            context: Context dictionary with disaster data
            report_type: Type of report to generate

        Returns:
            Generated report text
        """
        prompt = self._build_report_prompt(context, report_type)
        return await self.generate_text(prompt, temperature=0.5)

    def _build_report_prompt(self, context: Dict[str, Any], report_type: str) -> str:
        """Build prompt for report generation."""
        if report_type == "disaster_report":
            return f"""You are an expert disaster response analyst. Generate a comprehensive, professional disaster response report based on the following data:

DISASTER DATA:
{self._format_context(context)}

Please generate a detailed report that includes:
1. Executive Summary (2-3 sentences)
2. Risk Assessment Analysis
3. Key Findings
4. Recommended Actions
5. Priority Items

Write in a clear, professional tone suitable for emergency management officials."""

        elif report_type == "health_advisory":
            return f"""You are a public health expert. Generate clear, actionable health advisories based on the following disaster information:

DISASTER INFORMATION:
{self._format_context(context)}

Please provide:
1. Health risks specific to this disaster type
2. Precautions for the general public
3. Special considerations for vulnerable populations (elderly, children, pregnant women, people with chronic conditions)
4. When to seek medical attention

Write in clear, accessible language that the general public can understand."""

        else:
            return f"Generate a report based on: {self._format_context(context)}"

    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format context dictionary into readable text."""
        import json
        return json.dumps(context, indent=2, default=str)

    async def analyze_risk(
        self,
        risk_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Use Gemini to analyze risk patterns and provide insights.

        Args:
            risk_data: Risk assessment data

        Returns:
            Analysis results
        """
        prompt = f"""Analyze the following disaster risk assessment data and provide insights:

RISK DATA:
{self._format_context(risk_data)}

Please provide:
1. Overall risk assessment
2. Key risk factors identified
3. Comparison with historical patterns (if applicable)
4. Confidence level in the assessment
5. Recommended monitoring frequency

Respond in JSON format with keys: assessment, risk_factors, confidence, monitoring_recommendation."""

        response_text = await self.generate_text(prompt, temperature=0.3)
        
        # Try to parse JSON from response
        try:
            import json
            import re
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {
            "analysis": response_text,
            "raw_response": response_text,
        }

