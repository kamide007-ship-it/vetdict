"""南相馬アニマルクリニックのサイトからの症状チャット呼び出し（CORS）の許可範囲を確かめる。

クリニックのサイトに許可するのは /api/diagnostic-chat/ だけで、
決済など他の API の許可は広げないこと。
"""

from api.vetdict_api import CLINIC_CHAT_RESOURCE, CLINIC_SITE_ORIGINS, _cors_resources


def test_clinic_site_is_allowed_only_for_diagnostic_chat():
    res = _cors_resources(["https://vetdict.info"])
    chat = res[CLINIC_CHAT_RESOURCE]["origins"]
    other = res[r"/api/*"]["origins"]
    for origin in CLINIC_SITE_ORIGINS:
        assert origin in chat
        assert origin not in other
    assert "https://vetdict.info" in chat
    assert "https://vetdict.info" in other


def test_env_origins_are_kept_and_clinic_added_once():
    res = _cors_resources([" https://vetdict.info ", "https://www.minamisoma-vet.com", ""])
    chat = res[CLINIC_CHAT_RESOURCE]["origins"]
    assert chat.count("https://www.minamisoma-vet.com") == 1
    assert "" not in chat
    assert res[r"/api/*"]["origins"] == ["https://vetdict.info", "https://www.minamisoma-vet.com"]


def test_chat_pattern_is_more_specific_than_catch_all():
    # flask-cors は長いパターンから順に当てるため、チャットの許可が /api/* より優先される
    assert len(CLINIC_CHAT_RESOURCE) > len(r"/api/*")
    assert CLINIC_CHAT_RESOURCE.startswith("/api/diagnostic-chat/")
