from fastapi.testclient import TestClient

from main import app


def test_english_verb_entry_and_both_mounts():
    with TestClient(app) as client:
        for prefix in ("", "/learningcenter"):
            home = client.get(f"{prefix}/english")
            assert home.is_success
            assert 'id="verb-forms-card"' in home.text
            assert 'id="map-test-card"' not in home.text
            assert 'id="map-test-section"' in home.text
            assert 'id="map-sprint-card"' in home.text
            page = client.get(f"{prefix}/english/verb-forms")
            assert page.is_success
            assert "过去式和分词" in page.text
            for name in ("sheet.js", "style.css", "practice.js", "bank.js"):
                assert client.get(f"{prefix}/static/verb_forms/{name}").is_success
