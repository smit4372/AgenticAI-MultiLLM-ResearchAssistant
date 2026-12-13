from unittest.mock import Mock, patch

import pytest

from core import llm
from core.llm import chat, chat_json, safe_parse


class TestSafeParse:
    def test_valid_json(self):
        result = safe_parse('{"status": "ok", "number": 42}')

        assert result == {"status": "ok", "number": 42}

    @pytest.mark.parametrize(
        "raw",
        [
            '```json\n{"status": "ok"}\n```',
            '```\n{"status": "ok"}\n```',
            '  {"status": "ok"}  ',
        ],
    )
    def test_json_format_variations(self, raw):
        assert safe_parse(raw) == {"status": "ok"}

    def test_invalid_json_without_retry(self):
        with pytest.raises(ValueError, match="JSON parsing failed"):
            safe_parse("invalid JSON")

    def test_retry_recovers_invalid_json(self):
        retry_fn = Mock(return_value='{"status": "recovered"}')

        result = safe_parse("invalid JSON", retry_fn=retry_fn)

        assert result == {"status": "recovered"}
        retry_fn.assert_called_once_with()

    def test_retry_fails_again(self):
        retry_fn = Mock(return_value="still invalid JSON")

        with pytest.raises(ValueError, match="JSON parsing failed after retry"):
            safe_parse("invalid JSON", retry_fn=retry_fn)

        retry_fn.assert_called_once_with()

    def test_valid_json_does_not_trigger_retry(self):
        retry_fn = Mock()

        result = safe_parse('{"status": "ok"}', retry_fn=retry_fn)

        assert result == {"status": "ok"}
        retry_fn.assert_not_called()


class TestChat:
    @patch("core.llm._get_client")
    def test_successful_response(self, mock_get_client):
        client = mock_get_client.return_value
        response = client.chat.completions.create.return_value

        response.choices = [Mock()]
        response.choices[0].message.content = "  Test response  "

        result = chat("System prompt", "User question")

        assert result == "Test response"
        client.chat.completions.create.assert_called_once()

    @patch("core.llm._get_client")
    def test_request_parameters(self, mock_get_client):
        client = mock_get_client.return_value
        response = client.chat.completions.create.return_value

        response.choices = [Mock()]
        response.choices[0].message.content = "Test"

        chat(
            system_prompt="System",
            user_message="Question",
            model="test-model",
            temperature=0.3,
            max_tokens=100,
        )

        client.chat.completions.create.assert_called_once_with(
            model="test-model",
            temperature=0.3,
            max_tokens=100,
            messages=[
                {"role": "system", "content": "System"},
                {"role": "user", "content": "Question"},
            ],
        )

    @patch("core.llm._get_client")
    def test_api_failure(self, mock_get_client):
        client = mock_get_client.return_value

        client.chat.completions.create.side_effect = Exception("API unavailable")

        with pytest.raises(RuntimeError, match="LLM call failed"):
            chat("System", "Question")


class TestChatJson:
    @patch("core.llm.chat")
    def test_valid_json_response(self, mock_chat):
        mock_chat.return_value = '{"status": "ok"}'

        result = chat_json("System", "Question")

        assert result == {"status": "ok"}
        mock_chat.assert_called_once()

    @patch("core.llm.chat")
    def test_malformed_response_triggers_retry(self, mock_chat):
        mock_chat.side_effect = [
            "invalid JSON",
            '{"status": "recovered"}',
        ]

        result = chat_json("System", "Question")

        assert result == {"status": "recovered"}
        assert mock_chat.call_count == 2

        retry_kwargs = mock_chat.call_args.kwargs

        assert retry_kwargs["temperature"] == 0.0
        assert "ONLY valid JSON" in retry_kwargs["system_prompt"]

    @patch("core.llm.chat")
    def test_retry_exhausted(self, mock_chat):
        mock_chat.side_effect = [
            "invalid JSON",
            "still invalid JSON",
        ]

        with pytest.raises(ValueError, match="JSON parsing failed after retry"):
            chat_json("System", "Question")

        assert mock_chat.call_count == 2


class TestGetClient:
    @pytest.fixture(autouse=True)
    def reset_client(self, monkeypatch):
        monkeypatch.setattr(llm, "_client", None)

    def test_missing_api_key(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        with pytest.raises(RuntimeError, match="OPENAI_API_KEY not found"):
            llm._get_client()

    @patch("core.llm.OpenAI")
    def test_client_initialization(self, mock_openai, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "dummy-test-key")

        client = llm._get_client()

        mock_openai.assert_called_once_with(
            api_key="dummy-test-key",
            timeout=30.0,
            max_retries=2,
        )
        assert client is mock_openai.return_value

    @patch("core.llm.OpenAI")
    def test_client_is_cached(self, mock_openai, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "dummy-test-key")

        first_client = llm._get_client()
        second_client = llm._get_client()

        assert first_client is second_client
        mock_openai.assert_called_once()
