"""LLMClient._build_cohere_params のユニットテスト."""

from unittest.mock import patch

import pytest

from oci.generative_ai_inference import models as genai_models

from reporter.web.llm_client import LLMClient


@pytest.fixture()
def llm_client() -> LLMClient:
    """OCI 認証をモックした LLMClient を返す."""
    with patch.object(LLMClient, "_create_client", return_value=None):
        return LLMClient(compartment_id="test-compartment")


class Test_build_cohere_params_メッセージクラス:
    """_build_cohere_params が正しいメッセージクラスを返すことを検証する."""

    def test_ユーザーメッセージはCohereUserMessageになる(self, llm_client: LLMClient) -> None:
        history = [{"role": "user", "content": "こんにちは"}]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 1
        assert isinstance(chat_history[0], genai_models.CohereUserMessage)
        assert chat_history[0].message == "こんにちは"

    def test_アシスタントメッセージはCohereChatBotMessageになる(self, llm_client: LLMClient) -> None:
        history = [{"role": "assistant", "content": "応答テスト"}]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 1
        assert isinstance(chat_history[0], genai_models.CohereChatBotMessage)
        assert chat_history[0].message == "応答テスト"

    def test_複数メッセージの会話履歴が正しく構築される(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": "こんにちは"},
            {"role": "assistant", "content": "こんにちは！"},
            {"role": "user", "content": "何ができますか？"},
            {"role": "assistant", "content": "お手伝いできます"},
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 4
        assert isinstance(chat_history[0], genai_models.CohereUserMessage)
        assert isinstance(chat_history[1], genai_models.CohereChatBotMessage)
        assert isinstance(chat_history[2], genai_models.CohereUserMessage)
        assert isinstance(chat_history[3], genai_models.CohereChatBotMessage)

    def test_直近10件に制限される(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": f"メッセージ{i}"} for i in range(15)
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 10


class Test_build_cohere_params_空メッセージ処理:
    """空メッセージを含む会話履歴が正しくスキップされることを検証する."""

    def test_空文字列メッセージはスキップされる(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": "こんにちは"},
            {"role": "assistant", "content": ""},
            {"role": "user", "content": "テスト"},
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 2

    def test_スペースのみメッセージはスキップされる(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": "こんにちは"},
            {"role": "assistant", "content": "   "},
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 1

    def test_Noneコンテンツはスキップされる(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": None},
            {"role": "assistant", "content": "応答"},
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is not None
        assert len(chat_history) == 1
        assert isinstance(chat_history[0], genai_models.CohereChatBotMessage)

    def test_全メッセージが空の場合chat_historyはNone(self, llm_client: LLMClient) -> None:
        history = [
            {"role": "user", "content": ""},
            {"role": "assistant", "content": "   "},
        ]
        _, chat_history = llm_client._build_cohere_params(history, "テスト")

        assert chat_history is None

    def test_空の履歴リストではchat_historyはNone(self, llm_client: LLMClient) -> None:
        _, chat_history = llm_client._build_cohere_params([], "テスト")

        assert chat_history is None

    def test_レポートコンテキストが正しく付加される(self, llm_client: LLMClient) -> None:
        content, _ = llm_client._build_cohere_params(
            [], "質問", report_context="レポートデータ"
        )

        assert "[レポートデータ]" in content
        assert "レポートデータ" in content
        assert "[ユーザーの質問]" in content
        assert "質問" in content
