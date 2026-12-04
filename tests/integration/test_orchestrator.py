import json
from pathlib import Path
from unittest.mock import patch

import pytest

from core.orchestrator import Orchestrator


@pytest.fixture
def mock_agents(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    with (
        patch("core.orchestrator.PlannerAgent") as planner,
        patch("core.orchestrator.RetrieverAgent") as retriever,
        patch("core.orchestrator.SummarizerAgent") as summarizer,
        patch("core.orchestrator.CriticAgent") as critic,
        patch("core.orchestrator.WriterAgent") as writer,
    ):
        planner.return_value.run.return_value = {
            "sub_questions": ["Question 1?", "Question 2?"],
            "keywords": [["keyword1"], ["keyword2"]],
            "scope": "Test research scope",
        }

        retriever.return_value.run.return_value = {
            "sub_question": "Question 1?",
            "snippets": [
                {
                    "text": "Example research information.",
                    "url": "https://example.com/research",
                    "title": "Research",
                }
            ],
        }

        summarizer.return_value.run.return_value = {
            "sub_question": "Question 1?",
            "facts": [
                {
                    "claim": "Example research finding.",
                    "source_url": "https://example.com/research",
                    "confidence": "high",
                }
            ],
        }

        critic.return_value.run.return_value = {
            "gaps": [],
            "contradictions": [],
            "requery_needed": False,
            "requery_questions": [],
        }

        writer.return_value.run.return_value = (
            "# Research Report\n\n"
            "## Executive Summary\n"
            "This is a generated report for testing the pipeline.\n\n"
            "## Findings\n"
            "Example research findings.\n\n"
            "## Limitations\n"
            "Mocked research sources.\n\n"
            "## References\n"
            "https://example.com/research\n"
        )

        yield {
            "planner": planner.return_value,
            "retriever": retriever.return_value,
            "summarizer": summarizer.return_value,
            "critic": critic.return_value,
            "writer": writer.return_value,
        }


@pytest.fixture
def requery_response():
    return {
        "gaps": ["Missing information"],
        "contradictions": [],
        "requery_needed": True,
        "requery_questions": ["Additional research question?"],
    }


@pytest.mark.integration
class TestOrchestrator:
    def test_happy_path(self, mock_agents):
        orchestrator = Orchestrator()
        report_path = orchestrator.run("Test research question?")

        assert Path(report_path).is_file()
        assert "# Research Report" in Path(report_path).read_text()

        mock_agents["planner"].run.assert_called_once()
        mock_agents["critic"].run.assert_called_once()
        mock_agents["writer"].run.assert_called_once()

        assert mock_agents["retriever"].run.call_count == 2
        assert mock_agents["summarizer"].run.call_count == 2
        assert len(orchestrator.trace) == 7

    def test_requery_loop(self, mock_agents, requery_response):
        mock_agents["critic"].run.side_effect = [
            requery_response,
            {
                "gaps": [],
                "contradictions": [],
                "requery_needed": False,
                "requery_questions": [],
            },
        ]

        orchestrator = Orchestrator()
        orchestrator.run("Test research question?")

        assert mock_agents["critic"].run.call_count == 2
        assert mock_agents["retriever"].run.call_count == 3
        assert mock_agents["summarizer"].run.call_count == 3
        mock_agents["writer"].run.assert_called_once()

    def test_max_critic_loops(self, mock_agents, requery_response):
        mock_agents["critic"].run.return_value = requery_response

        orchestrator = Orchestrator()
        orchestrator.run("Test research question?")

        assert mock_agents["critic"].run.call_count == 2
        mock_agents["writer"].run.assert_called_once()

    def test_trace_structure(self, mock_agents):
        orchestrator = Orchestrator()
        orchestrator.run("Test trace structure?")

        required_keys = {"agent", "timestamp", "input", "output"}

        for entry in orchestrator.trace:
            assert required_keys.issubset(entry)

        agent_names = [entry["agent"] for entry in orchestrator.trace]

        assert agent_names == [
            "Planner",
            "Retriever",
            "Summarizer",
            "Retriever",
            "Summarizer",
            "Critic",
            "Writer",
        ]

    def test_trace_saved_to_disk(self, mock_agents):
        orchestrator = Orchestrator()
        orchestrator.run("Test trace persistence?")

        trace_files = list(Path("outputs").glob("run_trace_*.json"))

        assert len(trace_files) == 1

        trace = json.loads(trace_files[0].read_text())

        assert trace["question"] == "Test trace persistence?"
        assert len(trace["steps"]) == len(orchestrator.trace)

    def test_planner_failure(self, mock_agents):
        mock_agents["planner"].run.side_effect = RuntimeError("Planner unavailable")

        with pytest.raises(RuntimeError, match="Planner unavailable"):
            Orchestrator().run("Test failure?")

        mock_agents["retriever"].run.assert_not_called()
        mock_agents["writer"].run.assert_not_called()

    def test_writer_failure(self, mock_agents):
        mock_agents["writer"].run.side_effect = RuntimeError("Writer unavailable")

        with pytest.raises(RuntimeError, match="Writer unavailable"):
            Orchestrator().run("Test failure?")

    @pytest.mark.parametrize(
        "question",
        [
            "How does CRISPR work?",
            "What is AI?",
            "Effect of lithium mining — 2024!",
            "A" * 200,
        ],
    )
    def test_safe_filename(self, question):
        orchestrator = Orchestrator.__new__(Orchestrator)
        slug = orchestrator._slugify(question)

        assert slug
        assert " " not in slug
        assert "?" not in slug
        assert "/" not in slug


@pytest.mark.integration
def test_job_specific_output_directories(mock_agents, tmp_path):
    question = "Identical research question?"

    first_dir = tmp_path / "job-one"
    second_dir = tmp_path / "job-two"

    first = Orchestrator(output_dir=first_dir)
    second = Orchestrator(output_dir=second_dir)

    first_report = Path(first.run(question))
    second_report = Path(second.run(question))

    assert first_report.is_file()
    assert second_report.is_file()

    assert first_report.parent == first_dir
    assert second_report.parent == second_dir
    assert first_report != second_report

    assert len(list(first_dir.glob("run_trace_*.json"))) == 1
    assert len(list(second_dir.glob("run_trace_*.json"))) == 1
