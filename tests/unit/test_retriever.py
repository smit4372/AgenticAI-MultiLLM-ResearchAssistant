from unittest.mock import Mock, patch

import pytest
import requests

from agents.retriever import (
    DUCKDUCKGO_URL,
    HEADERS,
    TIMEOUT,
    WIKI_RESULTS_PER_QUERY,
    WIKIPEDIA_SEARCH_URL,
    WIKIPEDIA_SUMMARY_URL,
    RetrieverAgent,
)


@pytest.fixture
def sample_input():
    return {
        "sub_question": "How does attention work?",
        "keywords": ["attention mechanism", "transformer model"],
    }


@pytest.fixture
def snippet_a():
    return {
        "text": "Attention mechanism explanation.",
        "url": "https://example.com/attention",
        "title": "Attention",
    }


@pytest.fixture
def snippet_b():
    return {
        "text": "Transformer architecture explanation.",
        "url": "https://example.com/transformer",
        "title": "Transformer",
    }


class TestRetrieverAgent:
    def test_duplicate_urls_removed(self, sample_input, snippet_a, snippet_b):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                return_value=[snippet_a],
            ),
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=snippet_b,
            ),
        ):
            result = retriever.run(sample_input)

        urls = [s["url"] for s in result["snippets"]]

        assert len(urls) == 2
        assert len(urls) == len(set(urls))
        assert snippet_a["url"] in urls
        assert snippet_b["url"] in urls

    def test_empty_results_trigger_fallback(self, sample_input, snippet_a):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                side_effect=[[], [], [snippet_a]],
            ) as mock_wiki,
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=None,
            ),
        ):
            result = retriever.run(sample_input)

        assert len(result["snippets"]) == 1
        assert result["snippets"][0] == snippet_a
        assert mock_wiki.call_count == 3
        mock_wiki.assert_called_with(sample_input["sub_question"])

    def test_wikipedia_only(self, sample_input, snippet_a):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                return_value=[snippet_a],
            ),
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=None,
            ),
        ):
            result = retriever.run(sample_input)

        assert result["snippets"] == [snippet_a]

    def test_duckduckgo_only(self, sample_input, snippet_b):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                return_value=[],
            ),
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=snippet_b,
            ),
        ):
            result = retriever.run(sample_input)

        assert result["snippets"] == [snippet_b]

    def test_all_sources_empty(self, sample_input):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                return_value=[],
            ),
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=None,
            ),
        ):
            result = retriever.run(sample_input)

        assert result["snippets"] == []

    def test_sub_question_preserved(self, sample_input):
        retriever = RetrieverAgent()

        with (
            patch.object(
                retriever,
                "_search_wikipedia",
                return_value=[],
            ),
            patch.object(
                retriever,
                "_search_duckduckgo",
                return_value=None,
            ),
        ):
            result = retriever.run(sample_input)

        assert result["sub_question"] == sample_input["sub_question"]


def make_response(payload):
    response = Mock()
    response.json.return_value = payload
    return response


@pytest.fixture(autouse=True)
def disable_request_delay():
    with patch("agents.retriever.time.sleep"):
        yield


class TestWikipediaSearch:
    @patch("agents.retriever.requests.get")
    def test_successful_search(self, mock_get, snippet_a):
        mock_get.return_value = make_response(
            {
                "query": {
                    "search": [
                        {"title": "Attention"},
                        {"title": "Unavailable"},
                        {},
                    ]
                }
            }
        )

        retriever = RetrieverAgent()

        with patch.object(
            retriever,
            "_fetch_wikipedia_summary",
            side_effect=[snippet_a, None],
        ) as mock_summary:
            result = retriever._search_wikipedia("attention")

        assert result == [snippet_a]
        assert mock_summary.call_count == 2

        mock_get.assert_called_once_with(
            WIKIPEDIA_SEARCH_URL,
            params={
                "action": "query",
                "list": "search",
                "srsearch": "attention",
                "srlimit": WIKI_RESULTS_PER_QUERY,
                "format": "json",
            },
            headers=HEADERS,
            timeout=TIMEOUT,
        )

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"query": {}},
            {"query": {"search": []}},
        ],
    )
    @patch("agents.retriever.requests.get")
    def test_empty_search_results(self, mock_get, payload):
        mock_get.return_value = make_response(payload)

        assert RetrieverAgent()._search_wikipedia("unknown") == []

    @pytest.mark.parametrize(
        "error",
        [
            requests.Timeout,
            requests.ConnectionError,
        ],
    )
    @patch("agents.retriever.requests.get")
    def test_network_failure(self, mock_get, error):
        mock_get.side_effect = error("Network unavailable")

        assert RetrieverAgent()._search_wikipedia("attention") == []

    @patch("agents.retriever.requests.get")
    def test_http_error(self, mock_get):
        response = make_response({})
        response.raise_for_status.side_effect = requests.HTTPError("503 Service Unavailable")
        mock_get.return_value = response

        assert RetrieverAgent()._search_wikipedia("attention") == []

    @patch("agents.retriever.requests.get")
    def test_invalid_json(self, mock_get):
        response = Mock()
        response.json.side_effect = requests.exceptions.JSONDecodeError("Invalid JSON", "", 0)
        mock_get.return_value = response

        assert RetrieverAgent()._search_wikipedia("attention") == []


class TestWikipediaSummary:
    @patch("agents.retriever.requests.get")
    def test_successful_summary(self, mock_get):
        mock_get.return_value = make_response(
            {
                "extract": "  Attention mechanism explanation.  ",
                "title": "Attention",
                "content_urls": {"desktop": {"page": "https://example.com/attention"}},
            }
        )

        result = RetrieverAgent()._fetch_wikipedia_summary("Attention")

        assert result == {
            "text": "Attention mechanism explanation.",
            "title": "Attention",
            "url": "https://example.com/attention",
        }

    @patch("agents.retriever.requests.get")
    def test_text_truncation_and_url_encoding(self, mock_get):
        mock_get.return_value = make_response({"extract": "x" * 3000})

        result = RetrieverAgent()._fetch_wikipedia_summary("Transformer (deep learning)")

        expected_url = WIKIPEDIA_SUMMARY_URL.format(title="Transformer%20%28deep%20learning%29")

        assert len(result["text"]) == 2000
        assert result["title"] == "Transformer (deep learning)"
        assert result["url"] == expected_url

        mock_get.assert_called_once_with(
            expected_url,
            headers=HEADERS,
            timeout=TIMEOUT,
        )

    @pytest.mark.parametrize("extract", ["", "   "])
    @patch("agents.retriever.requests.get")
    def test_empty_extract(self, mock_get, extract):
        mock_get.return_value = make_response({"extract": extract})

        assert RetrieverAgent()._fetch_wikipedia_summary("Empty") is None

    @pytest.mark.parametrize(
        "error",
        [
            requests.Timeout,
            requests.ConnectionError,
            requests.HTTPError,
        ],
    )
    @patch("agents.retriever.requests.get")
    def test_request_failure(self, mock_get, error):
        mock_get.side_effect = error("Request failed")

        assert RetrieverAgent()._fetch_wikipedia_summary("Attention") is None


class TestDuckDuckGoSearch:
    @patch("agents.retriever.requests.get")
    def test_successful_search(self, mock_get):
        mock_get.return_value = make_response(
            {
                "AbstractText": "  Example research information.  ",
                "AbstractURL": "https://example.com/research",
                "Heading": "Research",
            }
        )

        result = RetrieverAgent()._search_duckduckgo("research")

        assert result == {
            "text": "Example research information.",
            "url": "https://example.com/research",
            "title": "Research",
        }

        mock_get.assert_called_once_with(
            DUCKDUCKGO_URL,
            params={
                "q": "research",
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1",
            },
            headers=HEADERS,
            timeout=TIMEOUT,
        )

    @patch("agents.retriever.requests.get")
    def test_missing_source_and_heading(self, mock_get):
        mock_get.return_value = make_response({"AbstractText": "x" * 3000})

        result = RetrieverAgent()._search_duckduckgo("research")

        assert len(result["text"]) == 2000
        assert result["url"] == DUCKDUCKGO_URL
        assert result["title"] == "research"

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"AbstractText": ""},
            {"AbstractText": "   "},
        ],
    )
    @patch("agents.retriever.requests.get")
    def test_empty_abstract(self, mock_get, payload):
        mock_get.return_value = make_response(payload)

        assert RetrieverAgent()._search_duckduckgo("unknown") is None

    @pytest.mark.parametrize(
        "error",
        [
            requests.Timeout,
            requests.ConnectionError,
            requests.HTTPError,
        ],
    )
    @patch("agents.retriever.requests.get")
    def test_request_failure(self, mock_get, error):
        mock_get.side_effect = error("Request failed")

        assert RetrieverAgent()._search_duckduckgo("research") is None
