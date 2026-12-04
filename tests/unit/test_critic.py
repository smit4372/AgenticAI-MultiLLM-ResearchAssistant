from unittest.mock import patch

import pytest

from agents.critic import CriticAgent


@pytest.fixture
def sample_input():
    return {
        "sub_questions": [
            "What causes LLM hallucinations?",
            "How can hallucinations be reduced?",
        ],
        "all_facts": [
            {
                "claim": "LLMs predict tokens statistically.",
                "source_url": "https://example.com/llm",
                "confidence": "high",
            },
            {
                "claim": "RAG grounds model responses.",
                "source_url": "https://example.com/rag",
                "confidence": "high",
            },
        ],
    }


class TestCriticAgent:
    @patch("agents.critic.chat_json")
    def test_no_requery_required(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "gaps": [],
            "contradictions": [],
            "requery_needed": False,
            "requery_questions": [],
        }

        result = CriticAgent().run(sample_input)

        assert result["requery_needed"] is False
        assert result["requery_questions"] == []
        mock_chat.assert_called_once()

    @patch("agents.critic.chat_json")
    def test_requery_required(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "gaps": ["Missing mitigation details"],
            "contradictions": [],
            "requery_needed": True,
            "requery_questions": ["How does RLHF reduce hallucinations?"],
        }

        result = CriticAgent().run(sample_input)

        assert result["requery_needed"] is True
        assert len(result["requery_questions"]) == 1
        assert len(result["gaps"]) == 1

    @patch("agents.critic.chat_json")
    def test_empty_facts_trigger_requery(self, mock_chat, sample_input):
        sample_input["all_facts"] = []

        result = CriticAgent().run(sample_input)

        assert result["requery_needed"] is True
        assert result["requery_questions"] == sample_input["sub_questions"]
        assert len(result["gaps"]) == len(sample_input["sub_questions"])
        mock_chat.assert_not_called()

    @patch("agents.critic.chat_json")
    def test_unnecessary_requery_questions_removed(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "gaps": [],
            "contradictions": [],
            "requery_needed": False,
            "requery_questions": ["Unnecessary question"],
        }

        result = CriticAgent().run(sample_input)

        assert result["requery_needed"] is False
        assert result["requery_questions"] == []

    @patch("agents.critic.chat_json")
    def test_missing_requery_questions_fallback(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "gaps": ["Missing information"],
            "contradictions": [],
            "requery_needed": True,
            "requery_questions": [],
        }

        result = CriticAgent().run(sample_input)

        assert result["requery_questions"] == sample_input["sub_questions"]

    @patch("agents.critic.chat_json")
    def test_invalid_schema(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "gaps": [],
            "contradictions": [],
            "requery_questions": [],
        }

        with pytest.raises(ValueError, match="requery_needed"):
            CriticAgent().run(sample_input)

    @patch("agents.critic.chat_json")
    def test_llm_failure(self, mock_chat, sample_input):
        mock_chat.side_effect = RuntimeError("LLM unavailable")

        with pytest.raises(RuntimeError, match="LLM unavailable"):
            CriticAgent().run(sample_input)
