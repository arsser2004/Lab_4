# Лабораторная работа №4
## Тема: Автоматизированное документирование REST API с использованием OpenAPI (Swagger)

### Цель работы
1. Изучить спецификацию OpenAPI как стандарт описания веб-сервисов.
2. Освоить автоматическую генерацию документации на основе кода приложения (Code-First подход).
3. Научиться аннотировать контроллеры, DTO и модели метаданными для интерактивной документации.
4. Реализовать разделение конфигурации документации для сред разработки (`development` / `local`) и промышленной эксплуатации (`production`).
5. Настроить отображение схем безопасности (JWT, Cookies, OAuth) в Swagger UI для тестирования защищённых эндпоинтов.
6. Закрепить навыки описания примеров запросов, ответов и кодов ошибок.

### Используемые технологии  
- **Язык программирования:** Python 3.12  
- **Веб-фреймворк:** FastAPI (0.115.11) — встроенная генерация OpenAPI  
- **ASGI-сервер:** Uvicorn (0.34.0)  
- **СУБД:** PostgreSQL 16  
- **ORM / миграции:** SQLAlchemy (2.0.36), Alembic (1.14.0)  
- **Валидация и схемы:** Pydantic (2.10.3)  
- **Контейнеризация:** Docker + Docker Compose  
- **Тестирование API:** Swagger UI (`/api/docs`), Postman / cURL  

---

## Ход выполнения работы  

### 1. Структура проекта  
Приложение объединяет функциональность Lab_1–Lab_3 и документирует её через OpenAPI. В документации отражены все эндпоинты:
- **Lab_1** — `GET /info` (дни до Нового года);
- **Lab_2** — CRUD `/events`, пагинация, soft delete;
- **Lab_3** — `/auth/*`, OAuth, сброс пароля, `owner_id` на событиях.

Swagger UI доступен по пути **`/api/docs`**. В режиме `production` документация отключена.

Структура проекта:

```
lab_4/
├── app/
│   ├── main.py                 # условный Swagger, custom_openapi
│   ├── config.py               # APP_ENV, метаданные API
│   ├── openapi/
│   │   ├── schema.py           # securitySchemes, теги
│   │   └── responses.py        # стандартные примеры ошибок
│   ├── controllers/
│   │   ├── info.py             # тег Info
│   │   ├── auth.py             # тег Auth, responses
│   │   └── events.py           # тег Events, responses
│   ├── schemas/                # DTO с Field, examples
│   │   ├── info.py
│   │   ├── auth.py
│   │   ├── event.py
│   │   ├── pagination.py
│   │   └── common.py
│   ├── dependencies/
│   │   └── auth.py             # CookieAuth для OpenAPI (замок)
│   ├── models/
│   ├── services/
│   ├── security/
│   ├── core/
│   └── middleware/
├── alembic/
├── docker-compose.yml
├── Dockerfile
├── entrypoint.sh
├── requirements.txt
├── .env.example
└── README.md
```

Ручные YAML/JSON файлы спецификации **не создавались** — документация собирается автоматически из кода (Code-First).

### 2. Конфигурация окружения и условный запуск
В `app/config.py` добавлена переменная `APP_ENV` и свойства:
- `is_production` — `true` при `APP_ENV=production` или `prod`;
- `swagger_enabled` — документация доступна во всех режимах, **кроме production**.

В `app/main.py` при `swagger_enabled=True` регистрируются маршруты:
- Swagger UI — `/api/docs`;
- ReDoc — `/api/redoc`;
- JSON-схема — `/api/openapi.json`.

При `APP_ENV=production` все три URL возвращают **404 Not Found**, REST API продолжает работать.

Пример `.env`:

    ```env
APP_ENV=development

DB_USER=student
DB_PASSWORD=Password
DB_NAME=wp_labs
DB_HOST=localhost
DB_PORT=5432
PORT=4200

JWT_ACCESS_SECRET=change_me_access_secret_in_production
JWT_REFRESH_SECRET=change_me_refresh_secret_in_production
JWT_ACCESS_EXPIRATION=15m
JWT_REFRESH_EXPIRATION=7d

OAUTH_PROVIDER=yandex
CLIENT_ID=your_client_id
CLIENT_SECRET=your_client_secret
CALLBACK_URL=http://localhost:4200/auth/oauth/yandex/callback
OAUTH_SUCCESS_REDIRECT=http://localhost:4200/api/docs

COOKIE_SECURE=false
COOKIE_SAMESITE=lax
PASSWORD_RESET_EXPOSE_TOKEN=true
```

После успешного OAuth-потока (Lab_3) пользователь перенаправляется на `OAUTH_SUCCESS_REDIRECT` — по умолчанию `/api/docs`.

### 3. Модуль OpenAPI  
Создан пакет `app/openapi/`:

**`schema.py`** — функция `build_openapi()` расширяет автоматически сгенерированную схему FastAPI:
- описание тегов **Info**, **Auth**, **Events**;
- схемы безопасности в `components.securitySchemes`.

**`responses.py`** — переиспользуемые описания HTTP-ответов с примерами тел:
- **400** — ошибка валидации;
- **401** — требуется авторизация;
- **403** — недостаточно прав;
- **404** — ресурс не найден;
- **409** — конфликт данных;
- **500** — внутренняя ошибка.

Наборы `PUBLIC_ERRORS`, `AUTH_PUBLIC_ERRORS`, `PROTECTED_ERRORS`, `EVENT_READ_ERRORS`, `EVENT_WRITE_ERRORS` подключаются в декораторах маршрутов через параметр `responses=`.

### 4. Аннотирование контроллеров  
Все контроллеры обновлены метаданными OpenAPI:

| Тег | Контроллер | Содержание |
| :--- | :--- | :--- |
| **Info** | `info.py` | `GET /info` (Lab_1) |
| **Auth** | `auth.py` | регистрация, вход, refresh, whoami, logout, OAuth, сброс пароля (Lab_3) |
| **Events** | `events.py` | CRUD `/events` (Lab_2 + защита Lab_3) |

Для каждого эндпоинта указаны: `summary`, `description`, `response_model`, коды ответов с примерами ошибок.

Защищённые маршруты используют зависимость `require_cookie_auth` с `Security(CookieAuth)` — в Swagger UI отображается значок **замка**.

### 5. Документирование DTO  
Pydantic-модели в `app/schemas/` дополнены:
- `Field(..., description=..., examples=[...])` — описание и примеры полей;
- `json_schema_extra={"example": {...}}` — пример всего объекта в Swagger;
- `format: password` для полей пароля во входных схемах.

Ответ **`UserProfileResponse`** содержит только публичные поля (`id`, `email`, `phone`, `createdAt`). Чувствительные данные из ORM-модели (`password_hash`, `salt`, `yandex_id`, хеши токенов) **не попадают** в схему ответа Swagger.

### 6. Схемы безопасности (Security Schemes)  
В OpenAPI описаны четыре схемы:

| Схема | Тип | Назначение |
| :--- | :--- | :--- |
| **CookieAuth** | apiKey (cookie `access_token`) | Access JWT в HttpOnly cookie — основной способ авторизации (Lab_3) |
| **RefreshCookieAuth** | apiKey (cookie `refresh_token`) | Refresh JWT для `POST /auth/refresh` |
| **BearerAuth** | http (bearer JWT) | Документационная схема; в production токены передаются только через cookies |
| **OAuth2Yandex** | oauth2 (authorizationCode) | Поток Yandex ID: authorize + token URL (Lab_3) |

При запросах из Swagger UI на том же origin (`localhost:4200`) браузер **автоматически** отправляет HttpOnly cookies после `POST /auth/login` или `POST /auth/register`.

### 7. Полный перечень эндпоинтов в документации  

| Метод | URI | Тег | Описание | Доступ |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/info` | Info | Дней до Нового года (Lab_1) | Public |
| `POST` | `/auth/register` | Auth | Регистрация + cookies | Public |
| `POST` | `/auth/login` | Auth | Вход + cookies | Public |
| `POST` | `/auth/refresh` | Auth | Обновление пары токенов | Refresh cookie |
| `GET` | `/auth/whoami` | Auth | Текущий пользователь | Private 🔒 |
| `POST` | `/auth/logout` | Auth | Выход из сессии | Private 🔒 |
| `POST` | `/auth/logout-all` | Auth | Выход из всех сессий | Private 🔒 |
| `GET` | `/auth/oauth/{provider}` | Auth | Старт OAuth Yandex | Public |
| `GET` | `/auth/oauth/{provider}/callback` | Auth | Callback OAuth | Public |
| `POST` | `/auth/forgot-password` | Auth | Запрос сброса пароля | Public |
| `POST` | `/auth/reset-password` | Auth | Установка нового пароля | Public |
| `GET` | `/events` | Events | Список событий (пагинация) | Private 🔒 |
| `GET` | `/events/{id}` | Events | Событие по ID | Private 🔒 |
| `POST` | `/events` | Events | Создать событие | Private 🔒 |
| `PUT` | `/events/{id}` | Events | Полное обновление | Private 🔒 |
| `PATCH` | `/events/{id}` | Events | Частичное обновление | Private 🔒 |
| `DELETE` | `/events/{id}` | Events | Мягкое удаление | Private 🔒 |

### 8. Проверка через Swagger UI  
Рекомендуемый порядок тестирования в `/api/docs`:

1. **GET /info** — публичный эндпоинт, ответ `200 OK`.
2. **POST /auth/register** или **POST /auth/login** — cookies `access_token` и `refresh_token` устанавливаются автоматически.
3. **GET /auth/whoami** — профиль авторизованного пользователя (`200 OK`, замок).
4. **GET /events** — список событий текущего пользователя.
5. **POST /events** — создание события (`201 Created`).
6. Без предварительного входа **GET /events** возвращает **401 Unauthorized** — ошибка отображается в Swagger с примером тела ответа.
7. Попытка изменить чужое событие — **403 Forbidden** (проверка `owner_id` из Lab_3).

### 9. Документация  
Данный файл `README.md` содержит описание проекта, инструкции по запуску, перечень эндпоинтов и ответы на контрольные вопросы. Полный пример переменных окружения — в `.env.example`.

---

## Инструкции по запуску  

**Предварительные требования:** установленные Docker и Docker Compose.

1. Перейдите в папку проекта:
   ```
   cd lab_4
   ```
2. Создайте файл `.env` на основе примера:
   ```
   copy .env.example .env
   ```
   Укажите пароль PostgreSQL в `DB_PASSWORD`. Для OAuth Yandex (Lab_3) заполните `CLIENT_ID` и `CLIENT_SECRET`.
3. Запуск приложения и базы данных:
   ```
   docker-compose up --build
   ```
4. Проверка:
   - http://localhost:4200/info — эндпоинт Lab_1;
   - http://localhost:4200/api/docs — Swagger UI (Lab_4);
   - http://localhost:4200/api/redoc — альтернативная документация;
   - http://localhost:4200/api/openapi.json — JSON-спецификация OpenAPI.

Остановка контейнеров:
```
docker-compose down
```

### Режим production (документация отключена)  
Для проверки блокировки Swagger установите `APP_ENV=production` и пересоздайте контейнер приложения:

```powershell
$env:APP_ENV='production'
docker compose up -d --force-recreate app
```

- http://localhost:4200/api/docs → **404 Not Found**
- http://localhost:4200/info → **200 OK** (API работает)

Верните `APP_ENV=development` для локальной работы.

### Примеры запросов  

**PowerShell** (удобно для работы с cookies):

```powershell
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
Invoke-RestMethod -Uri 'http://localhost:4200/auth/register' -Method Post `
  -ContentType 'application/json' `
  -Body '{"email":"student@example.com","password":"Password1!"}' `
  -WebSession $session

Invoke-RestMethod -Uri 'http://localhost:4200/auth/whoami' -WebSession $session
Invoke-RestMethod -Uri 'http://localhost:4200/events' -WebSession $session
```

**cURL** — создание события (после входа, с файлом cookies):

```
curl -X POST http://localhost:4200/events ^
  -b cookies.txt -c cookies.txt ^
  -H "Content-Type: application/json" ^
  -d "{\"name\": \"Новый год\", \"description\": \"Праздник\", \"status\": \"planned\", \"target_date\": \"2027-01-01\"}"
```

---

## Ответы на контрольные вопросы  

**1. Что такое спецификация OpenAPI и чем она отличается от Swagger UI?**  
OpenAPI Specification (OAS) — машиночитаемый стандарт описания REST API: пути, методы, параметры, схемы данных, коды ответов и схемы безопасности. Это «контракт» API в формате JSON/YAML. Swagger UI — инструмент визуализации: он **читает** OpenAPI-спецификацию и отображает интерактивную документацию, позволяя выполнять запросы из браузера. Спецификация — данные; Swagger UI — интерфейс для работы с ними.

**2. Какие существуют подходы Code-First и Design-First? Какой использовался в работе?**  
**Design-First** — сначала проектируют и описывают API в OpenAPI-файле, затем пишут код по спецификации. **Code-First** — код (контроллеры, DTO, аннотации) является источником истины, спецификация генерируется автоматически. В данной работе использован **Code-First** через FastAPI + Pydantic.  
Плюсы Code-First: документация всегда синхронизирована с кодом, меньше дублирования, быстрее итерации. Минусы: сложнее заранее согласовать контракт с внешними командами; при плохих аннотациях документация может быть неполной.

**3. Почему важно скрывать документацию API в production? Какие риски?**  
Открытая документация раскрывает структуру API: все эндпоинты, параметры, схемы авторизации, примеры данных. Злоумышленник получает «карту» для атак (перебор эндпоинтов, поиск уязвимостей, обход авторизации). Также документация может содержать внутренние названия полей и бизнес-логику. В Lab_4 при `APP_ENV=production` маршруты `/api/docs`, `/api/redoc` и `/api/openapi.json` отключены на уровне приложения.

**4. Как документировать Authentication Schemes при HttpOnly Cookies?**  
В OpenAPI 3.x для cookies используется схема типа `apiKey` с `"in": "cookie"` и именем cookie (у нас — `access_token`, `refresh_token`). В описании схемы указывается, что реальное приложение использует HttpOnly cookies, недоступные JavaScript. Дополнительно можно описать `http` + `bearer` как документационную альтернативу. При тестировании в Swagger UI на том же origin браузер отправляет cookies автоматически после login/register; замок на эндпоинте показывает требование авторизации.

**5. Зачем нужны примеры в документации API?**  
Примеры (`examples` в Pydantic, `json_schema_extra`, примеры тел ошибок в `responses`) показывают потребителю API ожидаемую структуру запроса и ответа без чтения всей схемы. Это ускоряет интеграцию фронтенда, написание клиентов и ручное тестирование в Swagger UI. Примеры ошибок (401, 403, 404) помогают корректно обрабатывать нештатные ситуации на клиенте.

**6. Какие HTTP-коды обязательно описывать для CRUD операций?**  
Минимальный набор для REST CRUD:
- **200 OK** — успешное чтение (`GET`) и обновление (`PUT`, `PATCH`);
- **201 Created** — успешное создание (`POST`);
- **204 No Content** — успешное удаление без тела (`DELETE`, в т.ч. soft delete);
- **400 Bad Request** — ошибка валидации входных данных;
- **401 Unauthorized** — отсутствие или невалидность авторизации (Lab_3);
- **403 Forbidden** — недостаточно прав (чужой ресурс, Lab_3);
- **404 Not Found** — ресурс не найден или удалён (soft delete, Lab_2);
- **409 Conflict** — конфликт данных (дубликат имени события, Lab_2);
- **500 Internal Server Error** — внутренняя ошибка сервера.

В Lab_4 все перечисленные коды описаны в контроллерах с примерами тел ответов для ошибок.
