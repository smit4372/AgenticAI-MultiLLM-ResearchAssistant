import pytest

from core.schemas import (
    CriticOutput,
    PlannerOutput,
    RetrieverOutput,
    SummarizerOutput,
    validate,
)


class TestSchemaValidation:
    @pytest.mark.parametrize(
        "schema, payload",
        [
            (
                PlannerOutput,
                {
                    "sub_questions": ["What is AI?"],
                    "keywords": [["artificial intelligence"]],
                    "scope": "Modern AI systems",
                },
            ),
            (
                RetrieverOutput,
                {
                    "sub_question": "What is AI?",
                    "snippets": [
                        {
                            "text": "AI is a field of computer science.",
                            "url": "https://example.com/ai",
                            "title": "Artificial Intelligence",
                        }
                    ],
                },
            ),
            (
                SummarizerOutput,
                {
                    "sub_question": "What is AI?",
                    "facts": [
                        {
                            "claim": "AI includes machine learning.",
                            "source_url": "https://example.com/ai",
                            "confidence": "high",
                        }
                    ],
                },
            ),
            (
                CriticOutput,
                {
                    "gaps": [],
                    "contradictions": [],
                    "requery_needed": False,
                    "requery_questions": [],
                },
            ),
        ],
    )
    def test_valid_payload(self, schema, payload):
        validate(schema, payload)

    @pytest.mark.parametrize(
        "schema, payload, missing_key",
        [
            (
                PlannerOutput,
                {"sub_questions": ["Q1"], "keywords": [["AI"]]},
                "scope",
            ),
            (
                RetrieverOutput,
                {"sub_question": "Q1"},
                "snippets",
            ),
            (
                SummarizerOutput,
                {"sub_question": "Q1"},
                "facts",
            ),
            (
                CriticOutput,
                {
                    "gaps": [],
                    "contradictions": [],
                    "requery_questions": [],
                },
                "requery_needed",
            ),
        ],
    )
    def test_missing_required_field(self, schema, payload, missing_key):
        with pytest.raises(ValueError, match=missing_key):
            validate(schema, payload)
