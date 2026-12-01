import json

import pytest

from cargo_index.util import fetch


class _Resp:
    def __init__(self, status, body=b"", headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise fetch.requests.HTTPError(f"{self.status_code}")

    def iter_content(self, _chunk):
        yield self._body


def _patch(monkeypatch, responses):
    calls, sleeps = [], []
    it = iter(responses)
    monkeypatch.setattr(fetch.SESSION, "get", lambda url, **kw: calls.append(url) or next(it))
    monkeypatch.setattr(fetch.time, "sleep", sleeps.append)
    return calls, sleeps


def test_retries_429_then_succeeds(tmp_path, monkeypatch):
    calls, sleeps = _patch(monkeypatch, [_Resp(429, headers={"Retry-After": "2"}), _Resp(429), _Resp(200, b"ok")])
    dest = fetch.cached_download("https://x/y.csv", tmp_path / "y.csv")
    assert dest.read_bytes() == b"ok"
    assert len(calls) == 3
    assert sleeps == [2.0, fetch.RETRY_BASE_S * 2]
    assert json.loads((tmp_path / "y.csv.sha256.json").read_text())["bytes"] == 2


def test_gives_up_after_max_attempts(tmp_path, monkeypatch):
    calls, _ = _patch(monkeypatch, [_Resp(429)] * fetch.RETRY_MAX_ATTEMPTS)
    with pytest.raises(fetch.requests.HTTPError):
        fetch.cached_download("https://x/y.csv", tmp_path / "y.csv")
    assert len(calls) == fetch.RETRY_MAX_ATTEMPTS
    assert not (tmp_path / "y.csv").exists()


def test_retries_dropped_connection(tmp_path, monkeypatch):
    sleeps = []
    seq = iter([fetch.requests.ConnectionError("reset"), _Resp(200, b"ok")])

    def get(url, **kw):
        r = next(seq)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(fetch.SESSION, "get", get)
    monkeypatch.setattr(fetch.time, "sleep", sleeps.append)
    assert fetch.cached_download("https://x/y.csv", tmp_path / "y.csv").read_bytes() == b"ok"
    assert sleeps == [fetch.RETRY_BASE_S]


def test_404_is_not_retried(tmp_path, monkeypatch):
    calls, sleeps = _patch(monkeypatch, [_Resp(404)])
    with pytest.raises(fetch.requests.HTTPError):
        fetch.cached_download("https://x/y.csv", tmp_path / "y.csv")
    assert len(calls) == 1 and sleeps == []


@pytest.mark.parametrize("header,default,expected", [
    ("7", 5.0, 7.0), (None, 5.0, 5.0), ("Wed, 21 Oct 2026 07:28:00 GMT", 5.0, 5.0), ("9999", 5.0, 300.0),
])
def test_retry_after(header, default, expected):
    assert fetch._retry_after_s(header, default) == pytest.approx(expected)
