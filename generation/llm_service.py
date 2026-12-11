
import os
import logging
from time import perf_counter
from ..observability.telemetry import get_tracer, record_llm
from dotenv import load_dotenv
from openai import OpenAI


logger = logging.getLogger(__name__)

load_dotenv()


class LLMService:

    def __init__(self):
        self.provider = os.getenv(
            "LLM_PROVIDER", "openrouter"
        ).lower()

        if self.provider != "openrouter":
            raise ValueError(
                f"Unsupported LLM provider: {self.provider}"
            )

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY missing from .env"
            )

        self.model = os.getenv(
            "OPENROUTER_MODEL", "openrouter/free"
        )

        self.client = OpenAI(
            base_url=os.getenv(
                "OPENROUTER_BASE_URL",
                "https://openrouter.ai/api/v1"
            ),
            api_key=api_key,
            default_headers={
                "X-OpenRouter-Title":
                    "Banking Intelligent Support Assistant"
            }
        )

    
    def chat(self, messages, user_prompt=None):
        """
        Supports both:
        chat(messages)
        chat(system_prompt, user_prompt)
        """

        logger.debug("#--->>LLM Service: CHAT : messgae: {messages},user_prompt={user_prompt} ")

        if user_prompt is not None:
            messages = [
            {"role": "system", "content": messages},
            {"role": "user", "content": user_prompt}
            ]

        if not isinstance(messages, list):
            raise TypeError("messages must be a list of message dictionaries")

        started = perf_counter()
        tracer = get_tracer()
        with tracer.start_as_current_span("llm.openrouter.chat_completion") as span:
            span.set_attribute("llm.provider", "openrouter")
            span.set_attribute("llm.model", self.model)
            span.set_attribute("llm.message_count", len(messages))
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
                    max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1500"))
                )
                answer = response.choices[0].message.content
                if not answer or not answer.strip():
                    raise RuntimeError("OpenRouter returned an empty response")
                duration_ms = (perf_counter() - started) * 1000
                span.set_attribute("llm.success", True)
                if getattr(response, "usage", None):
                    span.set_attribute("llm.prompt_tokens", getattr(response.usage, "prompt_tokens", 0) or 0)
                    span.set_attribute("llm.completion_tokens", getattr(response.usage, "completion_tokens", 0) or 0)
                record_llm(model=self.model, duration_ms=duration_ms, success=True)
                logging.getLogger(__name__).info("llm_call_completed provider=openrouter model=%s duration_ms=%.2f", self.model, duration_ms)
                return answer.strip()
            except Exception as exc:
                duration_ms = (perf_counter() - started) * 1000
                span.record_exception(exc)
                span.set_attribute("llm.success", False)
                record_llm(model=self.model, duration_ms=duration_ms, success=False)
                logging.getLogger(__name__).exception("llm_call_failed provider=openrouter model=%s", self.model)
                raise
    