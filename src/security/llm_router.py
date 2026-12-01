"""Resilient LLM Routing and Dynamic Fallback Mechanism."""
import time
from typing import List, Dict, Any, Optional, Tuple
from config.settings import settings


class LLMRouter:
    """Multi-tiered LLM invocation engine with automatic circuit breaking and fallback."""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.primary_model_name = settings.PRIMARY_MODEL
        self.fallback_model_name = settings.FALLBACK_MODEL
        self._init_clients()

    def _init_clients(self):
        self.gemini_available = False
        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.gemini_available = True
                print("[ROUTER] Gemini provider initialized.")
            except Exception as e:
                print(f"[WARNING] Could not init Gemini: {e}")

        self.azure_available = False
        if settings.AZURE_OPENAI_ENDPOINT and settings.AZURE_OPENAI_API_KEY:
            try:
                from openai import AzureOpenAI
                self.azure_client = AzureOpenAI(
                    azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                    api_key=settings.AZURE_OPENAI_API_KEY,
                    api_version=settings.AZURE_OPENAI_API_VERSION
                )
                self.azure_available = True
                print("[ROUTER] Azure OpenAI provider initialized.")
            except Exception as e:
                print(f"[WARNING] Could not init Azure OpenAI: {e}")

    def _call_gemini(self, model_name: str, system_prompt: str, user_prompt: str) -> str:
        import google.generativeai as genai
        clean_model = model_name.replace("models/", "")
        model = genai.GenerativeModel(
            model_name=clean_model,
            system_instruction=system_prompt,
            generation_config={"temperature": settings.TEMPERATURE, "max_output_tokens": settings.MAX_TOKENS}
        )
        response = model.generate_content(user_prompt, request_options={"timeout": 6})
        return response.text

    def _call_azure(self, system_prompt: str, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        completion = self.azure_client.chat.completions.create(
            model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
            messages=messages,
            temperature=settings.TEMPERATURE,
            max_tokens=settings.MAX_TOKENS
        )
        return completion.choices[0].message.content

    def _deterministic_synthesis_fallback(self, context_chunks: List[str], query: str) -> str:
        """Deterministic policy extractor if all external LLM APIs fail or run offline."""
        if not context_chunks:
            return "This specific information is not mentioned in our current policy documents. Please contact People Operations at peopleops@company.com for guidance."
            
        summary = ["**Summary from HR Policies:**\n"]
        for idx, chunk in enumerate(context_chunks[:3]):
            lines = [l.strip() for l in chunk.split("\n") if l.strip() and not l.startswith("[")]
            key_content = " ".join(lines[:4])
            if key_content:
                summary.append(f"- {key_content}")
            
        summary.append("\n*(Generated via offline resilient fallback engine)*")
        return "\n".join(summary)

    def generate(self, system_prompt: str, user_prompt: str, context_chunks: Optional[List[str]] = None) -> Tuple[str, str]:
        """Routes prompt through Primary -> Secondary Fallback -> Deterministic offline extractor.
        
        Returns:
            Tuple of (response_text, routed_model_identifier)
        """
        # Tier 1: Try Primary Provider
        if self.provider == "gemini" and self.gemini_available:
            try:
                print(f"[ROUTER] Routing to primary model: {self.primary_model_name}")
                text = self._call_gemini(self.primary_model_name, system_prompt, user_prompt)
                return text, f"Gemini ({self.primary_model_name})"
            except Exception as e:
                print(f"[ROUTER WARNING] Primary Gemini call failed: {e}. Routing to fallback...")

        elif self.provider == "azure_openai" and self.azure_available:
            try:
                print(f"[ROUTER] Routing to Azure OpenAI ({settings.AZURE_OPENAI_DEPLOYMENT_NAME})")
                text = self._call_azure(system_prompt, user_prompt)
                return text, f"Azure OpenAI ({settings.AZURE_OPENAI_DEPLOYMENT_NAME})"
            except Exception as e:
                print(f"[ROUTER WARNING] Azure OpenAI call failed: {e}. Routing to fallback...")

        # Tier 2: Secondary Gemini Model Fallback
        if self.gemini_available and self.fallback_model_name != self.primary_model_name:
            try:
                print(f"[ROUTER] Routing to fallback model: {self.fallback_model_name}")
                text = self._call_gemini(self.fallback_model_name, system_prompt, user_prompt)
                return text, f"Gemini Fallback ({self.fallback_model_name})"
            except Exception as e:
                print(f"[ROUTER WARNING] Fallback Gemini call failed: {e}")

        # Tier 3: Resilient Offline Rule Extractor
        print("[ROUTER] Activating deterministic offline synthesis fallback.")
        fallback_text = self._deterministic_synthesis_fallback(context_chunks or [], user_prompt)
        return fallback_text, "Resilient Heuristic Fallback"
