"""
Q&A Manager for Conversation Management Harness.
Handles trainee questions and instructor pilot responses.
"""

from __future__ import annotations

from typing import List, Dict, Any, Optional

from kernel.models import ConversationThread

class QAManager:
    """
    Manages Q&A pairs for a conversation thread.
    """

    def post_question(
        self,
        thread: ConversationThread,
        question_text: str,
        trainee_id: str,
    ) -> Dict[str, Any]:
        """
        Record a question from the trainee.

        Args:
            thread: The conversation thread.
            question_text: The text of the question.
            trainee_id: The ID of the trainee asking the question.

        Returns:
            The QA pair dictionary that was added.
        """
        qa_pair = {
            "question_id": f"q-{generate_id()[:8]}",
            "question_text": question_text,
            "trainee_id": trainee_id,
            "timestamp": self._now_ms(),
            "answer_text": None,
            "ip_id": None,
            "answered_at": None,
        }
        thread.qa_pairs.append(qa_pair)
        return qa_pair

    def answer_question(
        self,
        thread: ConversationThread,
        question_id: str,
        answer_text: str,
        ip_id: str,
    ) -> bool:
        """
        Provide an answer to a previously posted question.

        Args:
            thread: The conversation thread.
            question_id: The ID of the question to answer.
            answer_text: The text of the answer.
            ip_id: The ID of the instructor pilot answering.

        Returns:
            True if the question was found and answered, False otherwise.
        """
        for qa in thread.qa_pairs:
            if qa["question_id"] == question_id:
                qa["answer_text"] = answer_text
                qa["ip_id"] = ip_id
                qa["answered_at"] = self._now_ms()
                return True
        return False

    def get_unanswered_questions(self, thread: ConversationThread) -> List[Dict[str, Any]]:
        """
        Get a list of questions that have not yet been answered.

        Args:
            thread: The conversation thread.

        Returns:
            List of unanswered QA dictionaries.
        """
        return [qa for qa in thread.qa_pairs if qa["answer_text"] is None]

    @staticmethod
    def _now_ms() -> int:
        """Current timestamp in milliseconds."""
        import time
        return int(time.time() * 1000)


# Example usage and simple test
if __name__ == "__main__":
    from kernel.models import ConversationThread, ThreadState, generate_id
    from harnesses.conversation_management.factory import ThreadFactory
    from harnesses.conversation_management.fetcher import ConversationFetcher
    from kernel.models import OutreachDraft, ReviewDecision, Modality, ReviewAction, ReviewRole, now_ms

    # Create a minimal thread
    draft = OutreachDraft(
        draft_id=f"draft-{generate_id()[:8]}",
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Sample"},
        rationale="Test",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=draft.draft_id,
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Approved",
        timestamp=now_ms(),
        audit_hash="",
    )
    factory = ThreadFactory()
    thread = factory.create_thread(decision, draft)
    thread.state = ThreadState.ACKNOWLEDGED  # Assume we are past acknowledgment

    qam = QAManager()
    # Post a question
    qa = qam.post_question(thread, "What does this mean?", trainee_id=thread.trainee_id)
    print(f"Posted question: {qa['question_id']}")
    print(f"Unanswered questions: {len(qam.get_unanswered_questions(thread))}")

    # Answer the question
    ip_id = f"ip-{generate_id()[:8]}"
    success = qam.answer_question(thread, qa["question_id"], "It means you should proceed.", ip_id)
    print(f"Answered? {success}")
    print(f"Unanswered questions: {len(qam.get_unanswered_questions(thread))}")
    if not qam.get_unanswered_questions(thread):
        answered = thread.qa_pairs[0]
        print(f"Answer: {answered['answer_text']}")