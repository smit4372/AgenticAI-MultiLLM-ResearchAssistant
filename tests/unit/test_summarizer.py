from unittest.mock import patch

import pytest

from agents.summarizer import SummarizerAgent


@pytest.fixture
def sample_input():
    return {
        "sub_question": "What causes LLM hallucinations?",
        "snippets": [
            {
                "text": "LLMs generate text using statistical token prediction.",
                "url": "https://example.com/llm",
                "title": "Language Models",
            },
            {
                "text": "RAG grounds responses in retrieved documents.",
                "url": "https://example.com/rag",
                "title": "Retrieval Augmented Generation",
            },
        ],
    }


class TestSummarizerAgent:
    @patch("agents.summarizer.chat_json")
    def test_valid_response(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "sub_question": sample_input["sub_question"],
            "facts": [
                {
                    "claim": "LLMs predict tokens statistically.",
                    "source_url": "https://example.com/llm",
                    "confidence": "high",
                },
                {
                    "claim": "RAG grounds model responses.",
                    "source_url": "https://example.com/rag",
                    "confidence": "medium",
                },
            ],
        }

        result = SummarizerAgent().run(sample_input)

        assert result["sub_question"] == sample_input["sub_question"]
        assert len(result["facts"]) == 2
        assert result["facts"][0]["confidence"] == "high"
        mock_chat.assert_called_once()

    @patch("agents.summarizer.chat_json")
    def test_empty_snippets(self, mock_chat):
        result = SummarizerAgent().run(
            {
                "sub_question": "Unknown topic",
                "snippets": [],
            }
        )

        assert len(result["facts"]) == 1
        assert result["facts"][0]["confidence"] == "low"
        assert result["facts"][0]["source_url"] == "N/A"
        mock_chat.assert_not_called()

    @patch("agents.summarizer.chat_json")
    def test_invalid_confidence_normalized(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "sub_question": sample_input["sub_question"],
            "facts": [
                {
                    "claim": "Example claim",
                    "source_url": "https://example.com",
                    "confidence": "very_high",
                }
            ],
        }

        result = SummarizerAgent().run(sample_input)

        assert result["facts"][0]["confidence"] == "medium"

    @patch("agents.summarizer.chat_json")
    def test_missing_fact_field(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "sub_question": sample_input["sub_question"],
            "facts": [
                {
                    "claim": "Example claim",
                    "confidence": "high",
                }
            ],
        }

        with pytest.raises(ValueError):
            SummarizerAgent().run(sample_input)

    @patch("agents.summarizer.chat_json")
    def test_missing_facts_field(self, mock_chat, sample_input):
        mock_chat.return_value = {
            "sub_question": sample_input["sub_question"],
        }

        with pytest.raises(ValueError):
            SummarizerAgent().run(sample_input)

    @patch("agents.summarizer.chat_json")
    def test_llm_failure(self, mock_chat, sample_input):
        mock_chat.side_effect = RuntimeError("LLM unavailable")

        with pytest.raises(RuntimeError, match="LLM unavailable"):
            SummarizerAgent().run(sample_input)
