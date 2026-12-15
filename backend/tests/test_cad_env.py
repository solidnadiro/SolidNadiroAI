from nadiroforge import cad_env


def test_status_reports_download_size(monkeypatch):
    monkeypatch.setattr(cad_env, "installed", lambda: False)
    s = cad_env.status()
    assert s == {"installed": False, "download_mb": cad_env.DOWNLOAD_MB}


def test_install_skips_when_present(monkeypatch):
    monkeypatch.setattr(cad_env, "installed", lambda: True)
    monkeypatch.setattr(cad_env, "_uv", lambda say: (_ for _ in ()).throw(AssertionError("indirmemeli")))
    assert cad_env.install()["already"] is True


def test_uv_pinned_and_verified():
    assert cad_env.UV_VERSION in cad_env.UV_URL and len(cad_env.UV_SHA256) == 64
