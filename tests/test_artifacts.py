"""Tests for src/artifacts.py — model artifact management.

All tests are:
  - Offline: no real network requests.
  - Isolated: use tmp_path for filesystem operations.
  - Deterministic: no random state needed.

The download_model_artifact tests monkeypatch the requests.get call so they
exercise the streaming logic without hitting any real URL.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from src.artifacts import (
    download_model_artifact,
    ensure_model_artifact,
    model_exists,
)


# ---------------------------------------------------------------------------
# model_exists
# ---------------------------------------------------------------------------


class TestModelExists:
    def test_returns_false_when_path_does_not_exist(self, tmp_path):
        missing = tmp_path / "no_such_file.joblib"
        assert model_exists(missing) is False

    def test_returns_false_for_empty_file(self, tmp_path):
        empty = tmp_path / "empty.joblib"
        empty.write_bytes(b"")
        assert model_exists(empty) is False

    def test_returns_true_for_non_empty_file(self, tmp_path):
        real = tmp_path / "model.joblib"
        real.write_bytes(b"fake-model-bytes")
        assert model_exists(real) is True

    def test_returns_false_for_directory(self, tmp_path):
        d = tmp_path / "model.joblib"
        d.mkdir()
        assert model_exists(d) is False

    def test_uses_config_model_path_by_default(self, monkeypatch, tmp_path):
        fake_path = tmp_path / "model.joblib"
        monkeypatch.setattr("src.artifacts._get_model_path", lambda: fake_path)
        assert model_exists() is False
        fake_path.write_bytes(b"content")
        assert model_exists() is True


# ---------------------------------------------------------------------------
# download_model_artifact
# ---------------------------------------------------------------------------


def _make_fake_response(content: bytes = b"fake-model-content") -> MagicMock:
    """Return a mock that mimics requests.get(stream=True).__enter__."""
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.iter_content.return_value = [content[i : i + 8] for i in range(0, len(content), 8)]
    mock_response.__enter__ = lambda s: s
    mock_response.__exit__ = MagicMock(return_value=False)
    return mock_response


class TestDownloadModelArtifact:
    def test_returns_false_when_no_url(self, tmp_path):
        dest = tmp_path / "model.joblib"
        result = download_model_artifact(url=None, destination=dest)
        assert result is False
        assert not dest.exists()

    def test_creates_parent_directory(self, tmp_path, monkeypatch):
        nested = tmp_path / "subdir" / "model.joblib"
        fake_resp = _make_fake_response(b"bytes")

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = fake_resp
            result = download_model_artifact(
                url="http://fake-host/model.joblib",
                destination=nested,
            )

        assert nested.parent.is_dir()
        assert result is True

    def test_writes_file_content(self, tmp_path):
        dest = tmp_path / "model.joblib"
        content = b"serialised-sklearn-pipeline"
        fake_resp = _make_fake_response(content)

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = fake_resp
            result = download_model_artifact(
                url="http://fake-host/model.joblib",
                destination=dest,
            )

        assert result is True
        assert dest.read_bytes() == content

    def test_returns_false_and_cleans_up_on_http_error(self, tmp_path):
        dest = tmp_path / "model.joblib"
        mock_response = MagicMock()
        mock_response.__enter__ = lambda s: s
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.raise_for_status.side_effect = Exception("HTTP 403")

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = mock_response
            result = download_model_artifact(
                url="http://fake-host/model.joblib",
                destination=dest,
            )

        assert result is False
        assert not dest.exists()

    def test_returns_false_on_empty_download(self, tmp_path):
        dest = tmp_path / "model.joblib"
        fake_resp = _make_fake_response(b"")  # empty content

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = fake_resp
            result = download_model_artifact(
                url="http://fake-host/model.joblib",
                destination=dest,
            )

        assert result is False


# ---------------------------------------------------------------------------
# ensure_model_artifact
# ---------------------------------------------------------------------------


class TestEnsureModelArtifact:
    def test_returns_local_when_file_exists(self, tmp_path):
        existing = tmp_path / "model.joblib"
        existing.write_bytes(b"model-bytes")

        result = ensure_model_artifact(path=existing)

        assert result["available"] is True
        assert result["source"] == "local"
        assert result["path"] == str(existing)
        assert "found" in result["message"].lower()

    def test_returns_missing_when_no_file_and_no_url(self, tmp_path):
        missing = tmp_path / "model.joblib"

        result = ensure_model_artifact(path=missing, url=None)

        assert result["available"] is False
        assert result["source"] == "missing"
        assert "MODEL_ARTIFACT_URL" in result["message"]

    def test_downloads_when_missing_and_url_provided(self, tmp_path):
        dest = tmp_path / "model.joblib"
        fake_resp = _make_fake_response(b"downloaded-model")

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = fake_resp
            result = ensure_model_artifact(
                path=dest,
                url="http://fake-host/model.joblib",
            )

        assert result["available"] is True
        assert result["source"] == "downloaded"
        assert dest.exists()

    def test_returns_missing_when_download_fails(self, tmp_path):
        dest = tmp_path / "model.joblib"
        mock_response = MagicMock()
        mock_response.__enter__ = lambda s: s
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_response.raise_for_status.side_effect = Exception("Connection refused")

        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.return_value = mock_response
            result = ensure_model_artifact(
                path=dest,
                url="http://bad-host/model.joblib",
            )

        assert result["available"] is False
        assert result["source"] == "missing"

    def test_result_always_has_required_keys(self, tmp_path):
        missing = tmp_path / "model.joblib"
        result = ensure_model_artifact(path=missing, url=None)
        for key in ("available", "path", "source", "message"):
            assert key in result, f"Missing key: {key}"

    def test_does_not_raise_under_any_scenario(self, tmp_path):
        """ensure_model_artifact must never raise — it returns a dict."""
        missing = tmp_path / "nonexistent.joblib"
        # Should not raise even with bad URL
        with patch("src.artifacts.requests") as mock_requests:
            mock_requests.get.side_effect = Exception("Total failure")
            result = ensure_model_artifact(path=missing, url="http://bad/url")
        assert isinstance(result, dict)
