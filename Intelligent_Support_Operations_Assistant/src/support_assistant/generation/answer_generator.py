from .prompt_builder import build_messages
from .llm_service import LLMService
from .citation_generator import source_manifest
from .response_validator import validate_response

class AnswerGenerator:
    def __init__(self): self.llm = LLMService()
    def answer(self, question, retrieval_result):
        hits = retrieval_result["retrieved_chunks"]
        answer = self.llm.chat(build_messages(question, retrieval_result["context"]))
        return {"question": question, "answer": answer, "sources": source_manifest(hits),
                "validation": validate_response(answer, hits)}
