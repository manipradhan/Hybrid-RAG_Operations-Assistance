"""Backward-compatible facade; orchestration is implemented with LangGraph."""
from .graph import LangGraphSupportWorkflow

class SupportWorkflow(LangGraphSupportWorkflow):
    """Retains the previous public class name used by CLI and FastAPI."""
    pass
