"""Model artifact management for production deployments.

Handles three artifact scenarios:
  1. Local file already exists — use it directly.
  2. File missing but MODEL_ARTIFACT_URL is set — stream-download it.
  3. File missing and no URL — report cleanly; the app runs in degraded mode.

This module never raises in normal operation; callers receive a status dict
so they can decide whether to abort or continue in a degraded state.

Do NOT call download_model_artifact() during unit tests unless you explicitly
monkeypatch requests or point MODEL_ARTIFACT_URL at a local fixture server.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import requests as _requests
except ImportError:  # allow running without requests installed (tests mock it)
    _requests = None  # type: ignore[assignment]

# Expose as module attribute so tests can monkeypatch 'src.artifacts.requests'
requests = _requests

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Internal helpers — kept as module-level functions so tests can monkeypatch.
# ---------------------------------------------------------------------------


def _get_model_path() -> Path:
    """Return the model path from config (avoids circular import in tests)."""
    from src.config import MODEL_PATH  # noqa: PLC0415 — local import intentional

    return Path(MODEL_PATH)


def _get_artifact_url() -> Optional[str]:
    """Return MODEL_ARTIFACT_URL from the environment, or None."""
    return os.getenv("MODEL_ARTIFACT_URL") or None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def model_exists(path: Optional[Path] = None) -> bool:
    """Return True if the model artifact file exists and is non-empty.

    Parameters
    ----------
    path:
        Override the default MODEL_PATH for testing.
    """
    target = Path(path) if path is not None else _get_model_path()
    return target.is_file() and target.stat().st_size > 0


def download_model_artifact(
    url: Optional[str] = None,
    destination: Optional[Path] = None,
) -> bool:
    """Stream-download the model artifact from *url* to *destination*.

    Parameters
    ----------
    url:
        Override MODEL_ARTIFACT_URL for testing.
    destination:
        Override MODEL_PATH for testing.

    Returns
    -------
    bool
        True if the file was downloaded successfully, False otherwise.
    """
    target_url = url or _get_artifact_url()
    target_path = Path(destination) if destination is not None else _get_model_path()

    if not target_url:
        log.warning("download_model_artifact: no URL provided and MODEL_ARTIFACT_URL is not set.")
        return False

    log.info("Downloading model artifact from %s → %s", target_url, target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    if requests is None:
        log.error("'requests' package is not installed. Cannot download model artifact.")
        return False

    try:
        with requests.get(target_url, stream=True, timeout=120) as response:
            response.raise_for_status()
            with open(target_path, "wb") as fh:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        fh.write(chunk)

    except Exception as exc:  # noqa: BLE001
        log.error("Failed to download model artifact: %s", exc)
        # Remove partial file
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        return False

    # Validate file size
    if not target_path.is_file() or target_path.stat().st_size == 0:
        log.error("Downloaded file is empty or missing: %s", target_path)
        target_path.unlink(missing_ok=True)
        return False

    log.info("Model artifact downloaded successfully (%d bytes).", target_path.stat().st_size)
    return True


def ensure_model_artifact(
    path: Optional[Path] = None,
    url: Optional[str] = None,
) -> Dict[str, Any]:
    """Ensure the model artifact is available, downloading it if necessary.

    This is the primary entry-point called at startup. It never raises;
    callers should inspect the returned dict.

    Parameters
    ----------
    path:
        Override MODEL_PATH (useful in tests).
    url:
        Override MODEL_ARTIFACT_URL (useful in tests).

    Returns
    -------
    dict with keys:
        available (bool)   — True if the artifact is ready to use.
        path (str)         — Resolved path that was checked / written to.
        source (str)       — "local" | "downloaded" | "missing"
        message (str)      — Human-readable status.
    """
    target_path = Path(path) if path is not None else _get_model_path()
    target_url = url or _get_artifact_url()

    # ── Case 1: already on disk ──────────────────────────────────────────────
    if model_exists(target_path):
        msg = f"Model artifact found locally at {target_path}."
        log.info(msg)
        return {
            "available": True,
            "path": str(target_path),
            "source": "local",
            "message": msg,
        }

    # ── Case 2: missing but URL provided — attempt download ──────────────────
    if target_url:
        log.info("Model artifact missing. Attempting download from MODEL_ARTIFACT_URL.")
        success = download_model_artifact(url=target_url, destination=target_path)
        if success:
            msg = f"Model artifact downloaded successfully to {target_path}."
            return {
                "available": True,
                "path": str(target_path),
                "source": "downloaded",
                "message": msg,
            }
        msg = (
            f"Model artifact download failed from {target_url}. "
            "The API will run in degraded mode."
        )
        log.error(msg)
        return {
            "available": False,
            "path": str(target_path),
            "source": "missing",
            "message": msg,
        }

    # ── Case 3: missing, no URL ──────────────────────────────────────────────
    msg = (
        f"Model artifact not found at {target_path} and MODEL_ARTIFACT_URL is not set. "
        "Run './scripts/train.sh' locally or set MODEL_ARTIFACT_URL for deployment."
    )
    log.warning(msg)
    return {
        "available": False,
        "path": str(target_path),
        "source": "missing",
        "message": msg,
    }
