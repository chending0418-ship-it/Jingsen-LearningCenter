"""Performance shortcuts must preserve original assets, reports and static styles."""
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

import api.gallery as gallery_api
import api.report_history as history_api
from database import ReportRepository, database_for_data_root
from main import app
from services.gallery_service import GalleryService


def test_gallery_preview_keeps_orientation_and_respects_removal(tmp_path, monkeypatch):
    service = GalleryService(tmp_path)
    monkeypatch.setattr(gallery_api, "get_gallery_service", lambda: service)
    data = BytesIO()
    frame = Image.effect_noise((1600, 1200), 40).convert("RGB")
    exif = frame.getexif()
    exif[274] = 6
    frame.save(data, "JPEG", quality=96, exif=exif)
    item = service.create_item(data.getvalue(), "image/jpeg", title="Photo", caption="",
                               location="", shot_date=None, alt="Photo")
    url = item["image_url"]
    preview = url.removesuffix("image") + "preview"
    with TestClient(app) as client:
        response = client.get(preview)
        assert response.headers["content-type"] == "image/jpeg"
        assert Image.open(BytesIO(response.content)).size == (720, 960)
        assert len(response.content) < len(data.getvalue())
        assert client.get(url).content == data.getvalue()
        assert client.get(preview).content == response.content
        service.remove_item(item["id"])
        assert client.get(preview).status_code == 404


def test_gallery_falls_back_to_original(tmp_path, monkeypatch):
    service = GalleryService(tmp_path)
    monkeypatch.setattr(gallery_api, "get_gallery_service", lambda: service)
    with TestClient(app) as client:
        for data in (b"\x89PNG\r\n\x1a\nsmall", b"\x89PNG\r\n\x1a\n" + b"0" * 200000):
            item = service.create_item(data, "image/png", title="Photo", caption="",
                                       location="", shot_date=None, alt="Photo")
            response = client.get(item["image_url"].removesuffix("image") + "preview")
            assert response.history[0].status_code == 307
            assert response.content == data


def test_report_preview_preserves_full_day_totals_order_and_details(tmp_path, monkeypatch):
    repository = ReportRepository(database_for_data_root(tmp_path))
    monkeypatch.setattr(history_api.report_history_service, "_repository", repository)
    now = datetime.now()
    reports = []
    for i in range(120):
        created = now - timedelta(days=i // 7, minutes=i)
        reports.append(dict(id=str(i), module="word_palace" if i % 2 else "word_matching",
                            created_at=created.isoformat(), date=created.date().isoformat(),
                            total_count=3, correct_count=2, details=[{"id": i}, {"id": -i}]))
    repository.replace_all({"reports": reports})
    assert repository.read_all()["reports"] == reports
    with TestClient(app) as client:
        for suffix in ("", "&module=word_matching"):
            url = "/api/reports/history?days=60" + suffix
            full = client.get(url).json()
            preview = client.get(url + "&preview=true").json()
            assert len(full["daily"]) > 12 and len(full["reports"]) > 30
            assert preview == {"daily": full["daily"][:12], "reports": full["reports"][:30]}
            assert client.get(url).json() == full


def test_local_styles_available_without_admin_or_cdn():
    static = Path(__file__).resolve().parents[1] / "static"
    for name in ("english", "admin", "admin_create", "admin_detail", "admin_skills", "admin_word_matching"):
        html = (static / f"{name}.html").read_text()
        assert "cdn.tailwindcss.com" not in html
        assert 'href="/static/learning_utilities.css"' in html
    for name in ("admin_learning_theme", "learning_front_theme"):
        assert "@import" not in (static / f"{name}.css").read_text()
    with TestClient(app) as client:
        sheet = client.get("/static/learning_utilities.css")
        assert sheet.headers["content-type"].startswith("text/css")
        assert ".hidden{display:none" in "".join(sheet.text.split()) and ".text-red-600" in sheet.text
