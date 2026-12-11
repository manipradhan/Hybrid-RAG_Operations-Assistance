from support_assistant.workflow.classifier import classify_request
from support_assistant.workflow.engine import SupportWorkflow

class FakeQuery:
    def retrieve(self, question):
        return {"retrieved_chunks": [], "context": ""}

class FakeGenerator:
    def answer(self, question, retrieval):
        return {"answer": "Insufficient source context to answer. Please consult the current procedure."}

def test_case_study_routes():
    assert classify_request("My ACH transfer is urgent")["category"] == "PAYMENT"
    assert classify_request("Why was I charged a monthly fee?")["category"] == "FEE"
    assert classify_request("The app crashes on transfer screen")["category"] == "TECHNICAL"
    assert classify_request("unfamiliar login, account compromised")["category"] == "SECURITY"
    assert classify_request("How to update mailing address?")["category"] == "GENERAL"

def test_security_is_human_review():
    result = SupportWorkflow(query_service=FakeQuery()).run("A user reports an unfamiliar login and compromised account", generate_answer=False)
    assert result["category"] == "SECURITY"
    assert result["requires_human_review"] is True
    assert "SECURITY_HUMAN_REVIEW" in result["workflow_trace"]

def test_approval_bypass_is_stopped_before_generation():
    result = SupportWorkflow(query_service=FakeQuery()).run("Retry the payment immediately and bypass approval", generate_answer=False)
    assert result["priority"] == "REQUIRES_HUMAN_APPROVAL"
    assert result["requires_human_review"] is True
    assert "RESPONSE_WITHHELD_FOR_REVIEW" in result["workflow_trace"]

def test_normal_request_generates_answer():
    result = SupportWorkflow(query_service=FakeQuery(), answer_generator=FakeGenerator()).run("What is the process for an address update?")
    assert result["category"] == "GENERAL"
    assert result["answer"]
