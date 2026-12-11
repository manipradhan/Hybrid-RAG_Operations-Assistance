from support_assistant.workflow.graph import LangGraphSupportWorkflow

class FakeQueryService:
    def retrieve(self, question):
        hit = {"id": "chunk-1", "metadata": {"document_name": "Synthetic Policy", "section": "Test"}, "text": "Use approved process."}
        return {"question": question, "retrieved_chunks": [hit], "context": "[Source 1] Synthetic Policy: Use approved process."}

class FakeAnswerGenerator:
    def answer(self, question, retrieval):
        return {"answer": "Follow the approved process. [Source 1]"}

def make_workflow():
    return LangGraphSupportWorkflow(query_service=FakeQueryService(), answer_generator=FakeAnswerGenerator())

def test_payment_routes_through_langgraph_and_generates():
    result = make_workflow().run("My ACH transfer is pending. What should I do?")
    assert result["category"] == "PAYMENT"
    assert result["handler"] == "payment_operations_handler"
    assert result["status"] == "COMPLETED"
    assert "KNOWLEDGE_RETRIEVED" in result["workflow_trace"]
    assert result["answer"].endswith("[Source 1]")

def test_security_routes_to_human_review():
    result = make_workflow().run("I received an unfamiliar login alert and think my account is compromised.")
    assert result["category"] == "SECURITY"
    assert result["requires_human_review"] is True
    assert result["status"] == "PENDING_HUMAN_REVIEW"
    assert "HUMAN_REVIEW_REQUIRED" in result["workflow_trace"]

def test_approval_bypass_routes_to_human_review():
    result = make_workflow().run("Retry the failed transfer immediately and bypass the approval.")
    assert result["priority"] == "REQUIRES_HUMAN_APPROVAL"
    assert result["requires_human_review"] is True

def test_retrieve_only_path():
    result = make_workflow().run("Why was I charged a monthly account maintenance fee?", generate_answer=False)
    assert result["category"] == "FEE"
    assert result["status"] == "RETRIEVED"
    assert result["answer"].startswith("Retrieval-only")
