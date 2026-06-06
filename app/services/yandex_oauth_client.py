"""Клиент OAuth 2.0 Authorization Code для Yandex ID (без готовых auth-фреймворков)."""

from urllib.parse import urlencode

import httpx

from app.config import Settings, settings
from app.exceptions import BadRequestError, UnauthorizedError

YANDEX_AUTHORIZE_URL = "https://oauth.yandex.ru/authorize"
YANDEX_TOKEN_URL = "https://oauth.yandex.ru/token"
YANDEX_USER_INFO_URL = "https://login.yandex.ru/info"
YANDEX_SCOPES = "login:info login:email"

SUPPORTED_YANDEX_CALLBACK_PATHS = (
    "/auth/yandex/callback",
    "/auth/oauth/yandex/callback",
)


class YandexOAuthClient:
    """Authorization Code Grant к API Яндекс ID (без готовых OAuth-библиотек)."""

    def __init__(self, app_settings: Settings | None = None) -> None:
        self._settings = app_settings or settings

    def build_authorize_url(self, state: str) -> str:
        params: dict[str, str] = {
            "response_type": "code",
            "client_id": self._settings.client_id,
            "scope": YANDEX_SCOPES,
            "state": state,
        }
        # Yandex использует первый Redirect URI из настроек приложения, если параметр не передан.
        # Явная передача redirect_uri вызывает 400 при малейшем несовпадении с консолью.
        if self._settings.oauth_send_redirect_uri and self._settings.callback_url:
            params["redirect_uri"] = self._settings.callback_url

        return f"{YANDEX_AUTHORIZE_URL}?{urlencode(params)}"

    def exchange_code(self, code: str) -> dict:
        data: dict[str, str] = {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": self._settings.client_id,
            "client_secret": self._settings.client_secret,
        }
        if self._settings.oauth_send_redirect_uri and self._settings.callback_url:
            data["redirect_uri"] = self._settings.callback_url

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    YANDEX_TOKEN_URL,
                    data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            raise UnauthorizedError("OAuth authorization failed") from exc

    def fetch_user_info(self, yandex_access_token: str) -> dict:
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(
                    YANDEX_USER_INFO_URL,
                    headers={"Authorization": f"OAuth {yandex_access_token}"},
                    params={"format": "json"},
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            raise UnauthorizedError("Failed to fetch user profile from OAuth provider") from exc

    def validate_configuration(self) -> None:
        if not self._settings.client_id or not self._settings.client_secret:
            raise BadRequestError("OAuth client is not configured")


yandex_oauth_client = YandexOAuthClient()
