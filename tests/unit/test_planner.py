from unittest.mock import patch

import pytest

from agents.planner import PlannerAgent


class TestPlannerAgent:
    @pytest.fixture
    def valid_response(self):
        return {
            "sub_questions": [
                "What causes LLM hallucinations?",
                "How can hallucinations be reduced?",
                "How does RAG improve accuracy?",
            ],
            "keywords": [
                ["LLM hallucinations"],
                ["hallucination mitigation"],
                ["retrieval augmented generation"],
            ],
            "scope": "Transformer-based language models",
        }

    @patch("agents.planner.chat_json")
    def test_valid_research_plan(self, mock_chat, valid_response):
        mock_chat.return_value = valid_response

        result = PlannerAgent().run({"question": "Why do LLMs hallucinate?"})

        assert result == valid_response
        assert len(result["sub_questions"]) == 3
        assert len(result["keywords"]) == 3
        mock_chat.assert_called_once()

    @patch("agents.planner.chat_json")
    def test_mismatched_keyword_count(self, mock_chat):
        mock_chat.return_value = {
            "sub_questions": ["Q1", "Q2"],
            "keywords": [["keyword"]],
            "scope": "Test scope",
        }

        with pytest.raises(ValueError):
            PlannerAgent().run({"question": "Test question"})

    @patch("agents.planner.chat_json")
    def test_missing_required_field(self, mock_chat):
        mock_chat.return_value = {
            "sub_questions": ["Q1"],
            "keywords": [["keyword"]],
        }

        with pytest.raises(ValueError, match="scope"):
            PlannerAgent().run({"question": "Test question"})

    @patch("agents.planner.chat_json")
    def test_llm_failure(self, mock_chat):
        mock_chat.side_effect = RuntimeError("LLM unavailable")

        with pytest.raises(RuntimeError, match="LLM unavailable"):
            PlannerAgent().run({"question": "Test question"})

        mock_chat.assert_called_once()
