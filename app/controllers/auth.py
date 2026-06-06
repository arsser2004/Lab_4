"""
HTTP-эндпоинты /auth: регистрация, вход, refresh, whoami, logout, OAuth Yandex.
Токены клиенту отдаются только через Set-Cookie (HttpOnly).
"""

from fastapi import APIRouter, Depends, Request, Response, Security, status
from fastapi.responses import RedirectResponse

from app.config import settings
from app.dependencies.auth import (
    get_auth_service,
    refresh_cookie_security,
    require_cookie_auth,
)
from app.exceptions import BadRequestError, UnauthorizedError
from app.models.user import User
from app.openapi.responses import AUTH_PUBLIC_ERRORS, PROTECTED_ERRORS, PUBLIC_ERRORS
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserProfileResponse,
)
from app.schemas.common import MessageResponse
from app.security.cookies import (
    ACCESS_TOKEN_COOKIE,
    REFRESH_TOKEN_COOKIE,
    clear_auth_cookies,
    set_auth_cookies,
)
from app.security.oauth_state import (
    OAUTH_STATE_COOKIE,
    clear_oauth_state_cookie,
    generate_oauth_state,
    is_valid_oauth_state,
    set_oauth_state_cookie,
)
from app.services.auth_service import FORGOT_PASSWORD_MESSAGE, AuthService
from app.services.yandex_oauth_client import SUPPORTED_YANDEX_CALLBACK_PATHS, yandex_oauth_client

router = APIRouter(prefix="/auth", tags=["Auth"])

_SUPPORTED_PROVIDERS = {"yandex"}


def _issue_cookies(response: Response, auth_service: AuthService, user: User) -> UserProfileResponse:
    access_token, refresh_token = auth_service.issue_token_pair(user.id)
    set_auth_cookies(response, access_token, refresh_token)
    return auth_service.to_profile(user)


@router.post(
    "/register",
    response_model=UserProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация",
    description="Создаёт пользователя и устанавливает HttpOnly cookies access_token и refresh_token.",
    responses={201: {"description": "Пользователь создан"}, **AUTH_PUBLIC_ERRORS},
)
def register(
    data: RegisterRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    user = auth_service.register(data)
    return _issue_cookies(response, auth_service, user)


@router.post(
    "/login",
    response_model=UserProfileResponse,
    summary="Вход",
    description="Проверяет email и пароль, выдаёт пару JWT в HttpOnly cookies.",
    responses={200: {"description": "Успешный вход"}, **AUTH_PUBLIC_ERRORS},
)
def login(
    data: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    user = auth_service.login(data)
    return _issue_cookies(response, auth_service, user)


@router.post(
    "/refresh",
    response_model=UserProfileResponse,
    summary="Обновление токенов",
    description="Обменивает refresh_token cookie на новую пару access/refresh JWT.",
    responses={200: {"description": "Токены обновлены"}, **PROTECTED_ERRORS},
)
def refresh_tokens(
    request: Request,
    response: Response,
    _: str | None = Security(refresh_cookie_security),
    auth_service: AuthService = Depends(get_auth_service),
):
    refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE)
    if not refresh_token:
        raise UnauthorizedError("Refresh token required")

    access_token, new_refresh_token, user = auth_service.refresh_session(refresh_token)
    set_auth_cookies(response, access_token, new_refresh_token)
    return auth_service.to_profile(user)


@router.get(
    "/whoami",
    response_model=UserProfileResponse,
    summary="Текущий пользователь",
    description=(
        "Проверка авторизации для фронтенда: читает HttpOnly cookie access_token, "
        "возвращает профиль без чувствительных полей."
    ),
    responses={200: {"description": "Профиль авторизованного пользователя"}, **PROTECTED_ERRORS},
)
def whoami(
    current_user: User = Depends(require_cookie_auth),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.to_profile(current_user)


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Запрос сброса пароля",
    description="Создаёт одноразовый токен сброса. Ответ одинаков независимо от наличия email.",
    responses={200: {"description": "Запрос принят"}, **PUBLIC_ERRORS},
)
def forgot_password(
    data: ForgotPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    reset_token = auth_service.request_password_reset(data)
    return ForgotPasswordResponse(
        detail=FORGOT_PASSWORD_MESSAGE,
        reset_token=reset_token,
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Сброс пароля",
    description="Устанавливает новый пароль по токену из forgot-password. Отзывает все сессии.",
    responses={200: {"description": "Пароль изменён"}, **AUTH_PUBLIC_ERRORS},
)
def reset_password(
    data: ResetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.reset_password(data)
    return MessageResponse(detail="Password has been reset successfully")


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Выход из текущей сессии",
    responses={200: {"description": "Сессия завершена"}, **PROTECTED_ERRORS},
)
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(require_cookie_auth),
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.logout(
        request.cookies.get(ACCESS_TOKEN_COOKIE),
        request.cookies.get(REFRESH_TOKEN_COOKIE),
    )
    clear_auth_cookies(response)
    return MessageResponse(detail="Logged out")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Выход из всех сессий",
    responses={200: {"description": "Все сессии отозваны"}, **PROTECTED_ERRORS},
)
def logout_all(
    response: Response,
    current_user: User = Depends(require_cookie_auth),
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.logout_all(current_user.id)
    clear_auth_cookies(response)
    return MessageResponse(detail="All sessions terminated")


def _ensure_provider(provider: str) -> None:
    if provider not in _SUPPORTED_PROVIDERS:
        raise BadRequestError("Unsupported OAuth provider")


def _handle_oauth_callback(
    request: Request,
    auth_service: AuthService,
    code: str | None,
    state: str | None,
    error: str | None,
):
    if error:
        raise BadRequestError("OAuth authorization was denied")

    if not code or not state:
        raise BadRequestError("Missing OAuth parameters")

    if not is_valid_oauth_state(request.cookies.get(OAUTH_STATE_COOKIE), state):
        raise UnauthorizedError("Invalid OAuth state")

    token_payload = yandex_oauth_client.exchange_code(code)
    yandex_access_token = token_payload.get("access_token")
    if not yandex_access_token:
        raise UnauthorizedError("OAuth authorization failed")

    profile = yandex_oauth_client.fetch_user_info(yandex_access_token)
    yandex_id = str(profile.get("id", ""))
    if not yandex_id:
        raise UnauthorizedError("OAuth provider did not return user id")

    email = profile.get("default_email")
    user = auth_service.find_or_create_yandex_user(yandex_id, email)

    redirect = RedirectResponse(settings.oauth_success_redirect, status_code=status.HTTP_302_FOUND)
    clear_oauth_state_cookie(redirect)
    access_token, refresh_token = auth_service.issue_token_pair(user.id)
    set_auth_cookies(redirect, access_token, refresh_token)
    return redirect


@router.get(
    "/oauth/config",
    summary="OAuth redirect URI для Yandex",
    description=(
        "Показывает redirect_uri, который приложение отправляет в Yandex. "
        "Этот же URL должен быть указан в Yandex ID → Платформы → Веб-сервисы → Redirect URI."
    ),
    responses={200: {"description": "Текущая конфигурация OAuth"}},
)
def oauth_config():
    base = f"http://localhost:{settings.port}"
    return {
        "client_id": settings.client_id,
        "send_redirect_uri": settings.oauth_send_redirect_uri,
        "redirect_uri_in_env": settings.callback_url,
        "authorize_url_sent_to_yandex": yandex_oauth_client.build_authorize_url("example-state"),
        "supported_callback_urls": [f"{base}{path}" for path in SUPPORTED_YANDEX_CALLBACK_PATHS],
        "oauth_start_url": f"{base}/auth/oauth/yandex",
        "yandex_console": "https://oauth.yandex.ru/",
        "setup_checklist": [
            "Тип приложения: «Для авторизации пользователей»",
            "Платформы → Веб-сервисы → Redirect URI (первый в списке)",
            f"Redirect URI: {base}/auth/yandex/callback",
            "CLIENT_ID и CLIENT_SECRET — с этой же страницы приложения",
            "Права: login:info, login:email",
        ],
    }


@router.get(
    "/oauth/{provider}",
    summary="Старт OAuth (Yandex)",
    description=(
        "Редирект на Yandex ID (Authorization Code). После успеха — cookies и редирект на /api/docs. "
        "Схема OAuth2Yandex в OpenAPI описывает поток провайдера."
    ),
    responses={302: {"description": "Redirect на oauth.yandex.ru"}, **PUBLIC_ERRORS},
)
def oauth_start(provider: str):
    _ensure_provider(provider)
    yandex_oauth_client.validate_configuration()

    state = generate_oauth_state()
    redirect = RedirectResponse(
        yandex_oauth_client.build_authorize_url(state),
        status_code=status.HTTP_302_FOUND,
    )
    set_oauth_state_cookie(redirect, state)
    return redirect


@router.get(
    "/oauth/{provider}/callback",
    summary="Callback OAuth",
    description="Обмен code на токен Yandex, создание локальной сессии, установка cookies.",
    responses={302: {"description": "Redirect после успешного входа"}, **PROTECTED_ERRORS},
)
def oauth_callback(
    provider: str,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    _ensure_provider(provider)
    yandex_oauth_client.validate_configuration()
    return _handle_oauth_callback(request, auth_service, code, state, error)


@router.get(
    "/yandex/callback",
    summary="Callback OAuth (короткий путь)",
    description="Алиас для Yandex OAuth. URL совпадает с типичной регистрацией в Yandex ID.",
    include_in_schema=True,
    responses={302: {"description": "Redirect после успешного входа"}, **PROTECTED_ERRORS},
)
def yandex_callback_alias(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    yandex_oauth_client.validate_configuration()
    return _handle_oauth_callback(request, auth_service, code, state, error)
