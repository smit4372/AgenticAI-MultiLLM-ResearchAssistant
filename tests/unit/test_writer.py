from unittest.mock import patch

import pytest

from agents.writer import WriterAgent


@pytest.fixture
def sample_input():
    return {
        "question": "What causes LLM hallucinations?",
        "scope": "Transformer-based language models",
        "sub_questions": [
            "What causes hallucinations?",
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
                "confidence": "medium",
            },
            {
                "claim": "Hallucinations may be difficult to eliminate.",
                "source_url": "https://example.com/limitations",
                "confidence": "low",
            },
        ],
    }


@pytest.fixture
def sample_report():
    return """# Research Report

## Executive Summary
Language models can generate inaccurate information due to
statistical token prediction.

## Scope
Transformer-based language models.

## Findings
Retrieval augmented generation can ground model responses
in external information.

## Limitations
Some findings have low confidence and require further research.

## References
1. https://example.com/llm
2. https://example.com/rag
"""


class TestWriterAgent:
    @patch("agents.writer.chat")
    def test_valid_report(self, mock_chat, sample_input, sample_report):
        mock_chat.return_value = sample_report

        result = WriterAgent().run(sample_input)

        assert isinstance(result, str)
        assert result == sample_report
        assert len(result) > 100
        mock_chat.assert_called_once()

    @pytest.mark.parametrize(
        "invalid_report",
        [
            "",
            "Too short.",
            "x" * 20,
        ],
    )
    @patch("agents.writer.chat")
    def test_short_report_rejected(self, mock_chat, invalid_report, sample_input):
        mock_chat.return_value = invalid_report

        with pytest.raises(ValueError):
            WriterAgent().run(sample_input)

    @patch("agents.writer.chat")
    def test_custom_model(self, mock_chat, sample_input, sample_report):
        mock_chat.return_value = sample_report

        writer = WriterAgent(model="test-writer-model")
        writer.run(sample_input)

        mock_chat.assert_called_once()
        assert mock_chat.call_args.kwargs["model"] == "test-writer-model"

    @patch("agents.writer.chat")
    def test_llm_failure(self, mock_chat, sample_input):
        mock_chat.side_effect = RuntimeError("LLM unavailable")

        with pytest.raises(RuntimeError, match="LLM unavailable"):
            WriterAgent().run(sample_input)
