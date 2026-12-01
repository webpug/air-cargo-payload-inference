"""Cached, checksummed HTTP downloads. A file is never fetched twice."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from pathlib import Path

import requests

log = logging.getLogger(__name__)
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "cargo-index/0.1 (research)"

# Rate-limited hosts (e.g. the IEM METAR archive) answer bursts with 429; back off and retry.
RETRY_STATUS = frozenset({429, 502, 503, 504})
RETRY_MAX_ATTEMPTS = 7
RETRY_BASE_S = 5.0
RETRY_MAX_WAIT_S = 300.0


def _retry_after_s(header: str | None, default: float) -> float:
    """Seconds to wait: the server's numeric Retry-After if given, else ``default``; capped."""
    try:
        wait = float(header) if header else default
    except ValueError:  # HTTP-date form; not worth parsing
        wait = default
    return min(max(wait, 0.0), RETRY_MAX_WAIT_S)


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def cached_download(url: str, dest: Path, params: dict | None = None, force: bool = False) -> Path:
    """Download ``url`` to ``dest`` unless it already exists; record sha256 in a sidecar."""
    sidecar = dest.with_name(dest.name + ".sha256.json")
    if dest.exists() and not force:
        if not sidecar.exists():  # fetched by hand earlier; adopt it
            sidecar.write_text(json.dumps({"url": url, "params": params, "sha256": sha256_file(dest),
                                           "bytes": dest.stat().st_size}))
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    log.info("download %s -> %s", url, dest)
    for attempt in range(RETRY_MAX_ATTEMPTS):
        last = attempt == RETRY_MAX_ATTEMPTS - 1
        backoff = RETRY_BASE_S * 2 ** attempt
        try:
            with SESSION.get(url, params=params, stream=True, timeout=120) as r:
                if r.status_code in RETRY_STATUS and not last:
                    wait = _retry_after_s(r.headers.get("Retry-After"), backoff)
                    log.warning("download %s: HTTP %d, retrying in %.0f s", url, r.status_code, wait)
                    time.sleep(wait)
                    continue
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    f.writelines(r.iter_content(1 << 20))
                break
        except (requests.ConnectionError, requests.Timeout) as e:
            if last:
                raise
            log.warning("download %s: %s, retrying in %.0f s", url, type(e).__name__, backoff)
            time.sleep(backoff)
    tmp.rename(dest)
    sidecar.write_text(json.dumps({"url": url, "params": params, "sha256": sha256_file(dest),
                                   "bytes": dest.stat().st_size}))
    return dest
