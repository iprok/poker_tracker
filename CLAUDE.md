# poker_tracker

Учёт домашних покерных игр: кэш-игры (закупы, выходы, расчёт с банком), турниры, статистика и ROI
игроков. Два клиента над одной базой: **Telegram-бот** (группа игры и личка с ботом) и **веб-приложение
(PWA)**, которым пользуются со смартфона прямо за столом.

## Документация решений

`docs/` — решения и текущее состояние (`auth.md` — вход, веб-игра и турниры, `club.md` — раздел «Клуб»,
`i18n.md` — языки интерфейса, `testing.md` — тесты).
**Читать `docs/` перед существенными изменениями**; изменил решение или правило — обнови `docs/`
в том же коммите. `RULES.md` — правила стола (multi-buy, стоп-лосс, last call, докуп); это черновик
с разделом «На обсуждение», в коде пока **не реализован** — не внедрять без явной просьбы.

## Структура репозитория

Целевая структура — как в `../pool`: два **независимых** приложения, код не смешивать:

- `backend/` — Python: REST API, Telegram-бот, вся бизнес-логика и проверка прав доступа.
- `frontend/` — Vue 3 SPA/PWA, общается с backend только через REST.

Frontend **никогда** сам не решает, корректно ли действие (кратность выхода, остаток банка, активная
игра) — только backend. Клиентские проверки — лишь подсказка в UI.

Сейчас репозиторий плоский и стек отличается от целевого — см. «Текущее состояние и миграция».

### Ключевые решения

- Авторизация в вебе — **Telegram OIDC** (authorization code + PKCE, `state`/`nonce` в подписанной
  cookie); backend проверяет `id_token` по JWKS Telegram и выдаёт **JWT** в httpOnly-cookie на
  **30 дней**. Локально — dev-вход **Dev1 / Dev2 / Dev3** (админ / игрок / не в группе; `dev_login_enabled`, никогда в prod).
- Frontend и backend — на **одном домене** (frontend под `/app/`, API под `/api/`); CORS — только
  явный список `frontend_origins`.
- Один git-репозиторий (`git@github.com:RuslanKhudenko/poker_tracker.git`), frontend — **npm**.
- Язык интерфейса — **русский** по умолчанию; переводы **RU / EN / BG** (`docs/i18n.md`).
- Права: смотреть может любой вошедший; **действовать** (старт/закуп/выход/завершение) — только
  участник группы `channel_id` или `channel_tournament_id` (проверка через Bot API `getChatMember`).
  Турниры и `/ludoman` — только `admin_ids`.
- Игрок действует **только за себя**; за другого закупиться или выйти нельзя.
- Кэш-игра: одновременно **одна** активная игра; закуп — `chip_count` фишек за `chip_value`;
  выход — кратно половине закупа и не больше фишек в банке; итог игрока = выходы − закупы.
- Бот и веб пишут в **одну БД**; источник правды об активной игре — БД, не память процесса.
  Действия из веба бот публикует в группу с пометкой «(веб)» (кроме dev-пользователей).
- Деньги и фишки — из `config.json` (`chip_count`, `chip_value`, `currency`); не хардкодить.
- WebSocket не нужен: веб опрашивает состояние игры раз в 10 секунд.

---

## Backend

Стек и конвенции — как в `../pool/backend` (эталон: `../pool/CLAUDE.md`,
`../pool/backend/pyproject.toml`, `../pool/backend/src/pool/platform/`).
Единственное отличие — **Python 3.14** вместо 3.13.

Эта инструкция имеет приоритет над глобальными правилами с PHP/Symfony-примерами (coding-style,
database, messaging, testing) — их принципы (идемпотентность, один commit на use case, лимиты на
списки, тесты) действуют, но синтаксис и инструменты — питоновские.

### Стек

- **Python 3.14** (`.python-version`), менеджер — **uv**, `uv.lock`
  (системный python3 — 3.10, поэтому всегда `uv run ...`)
- Сборка: `hatchling`, layout `src/<pkg>/` + `apps/` (entrypoints: API и бот отдельно)
- HTTP: **FastAPI** + `uvicorn[standard]`
- Telegram-бот: **aiogram 3**
- БД: **SQLAlchemy 2.0** (async, imperative mapping) + **aiosqlite** (SQLite), миграции — **Alembic**
- DTO/конфиг: **Pydantic 2** + `pydantic-settings` (env / `.env`, шаблон — `.env.example`)
- ID: **UUIDv7** через `uuid6` для новых сущностей
- Dev: `pytest` + `pytest-asyncio` (`asyncio_mode = "auto"`), `httpx`, `ruff`, `mypy --strict`

### Архитектура

- Модульный монолит, гексагон: `src/<pkg>/modules/<m>/{domain,application,infrastructure,interfaces}`.
  Модули: `identity` (вход, сессии), `cash_game`, `tournament`, `stats`.
  Зависимости только внутрь: `interfaces → application → domain`; `infrastructure` реализует порты
  (`typing.Protocol` в `application/ports.py`).
- Бот и REST — это два `interfaces` над **одними и теми же** use cases: правила игры живут в одном
  месте, бот и веб их не дублируют.
- `src/<pkg>/shared/domain/` — `Entity`, `ValueObject`, `DomainEvent`, `errors`, `ids`.
- `src/<pkg>/platform/` — `settings`, `db`, `container` (DI), `unit_of_work`, `event_bus`, `migrations`.
- Модуль не читает чужие таблицы; межмодульное взаимодействие — через `application` или in-process `EventBus`.
- `UnitOfWork`: один `commit()` на use case; события публикуются после commit; хендлеры идемпотентны
  (уведомление в группу — обработчик события, его сбой не откатывает действие).
- Pydantic — только на границе (HTTP/Telegram), в домен не проникает.
- Ошибки домена → HTTP-конверт `{"error": {"code", "message"}}`.
- Чтение списков — всегда с лимитом.
- Секреты (токен бота, `jwt_secret`, Telegram client secret) — только из конфигурации, никогда в логах и URL.

### Тесты и миграции

- `tests/unit/` — домен и use cases на fake-репозиториях в памяти.
- `tests/integration/` — реальный SQLite в tmpdir + миграции. Фикстуры — `tests/conftest.py`.
- Telegram (Bot API, OIDC) в тестах всегда подменён; сетевые соединения запрещены.
- Тесты никогда не читают рабочие `config.json` и `poker_bot.db`.
- Alembic: `migrations/versions/NNNN_<slug>.py`, обязательно рабочий `downgrade()`.
  Схема существующей БД (`games`, `player_actions`, `players`, турнирные таблицы) — исходная миграция;
  данные игроков не терять.

### Инструменты (pyproject.toml)

- ruff: `line-length = 100`, `target-version = "py314"`, `select = ["E","F","I","UP","B"]`
- mypy: `strict = true`, `exclude = ["migrations/"]`

### Команды (из `backend/`)

- install: `uv sync --frozen` (первый раз — `uv sync`)
- unit: `uv run pytest tests/unit` · integration: `uv run pytest tests/integration`
- lint: `uv run ruff check .` · types: `uv run mypy src`
- migrations: `uv run alembic upgrade head` / `uv run alembic downgrade -1`

---

## Frontend

### Стек

- **Vue 3** + **TypeScript** (strict) + **Composition API** (`<script setup lang="ts">`)
- **Vite**, **Vue Router**, **Pinia**, **Tailwind CSS**, **vite-plugin-pwa**, **Axios**, **vue-i18n**
- ESLint + Prettier; тесты критичной логики — Vitest (+ Vue Test Utils)

### Структура `frontend/src/`

`components/` (переиспользуемые) · `views/` (страницы) · `layouts/` · `stores/` (Pinia) ·
`services/` (API-клиенты, Axios) · `composables/` · `router/` · `types/` · `utils/` · `assets/` (стили, ресурсы)

### Правила качества

- Строгая типизация, `any` — только с обоснованием.
- Тексты интерфейса — только через словари `src/i18n/locales/{ru,en,bg}`, новый ключ сразу во всех трёх.
- Бизнес-логику выносить из компонентов в stores/composables/services.
- Каждый экран с данными обрабатывает состояния **loading / empty / error**.
- Защита маршрутов для авторизованных (router guard); `401` от API — на экран входа.
- Необратимые действия (закуп, выход, завершение игры) — только через подтверждение (bottom sheet),
  кнопка блокируется на время запроса, чтобы не было двойной записи.
- Тестами покрывать критичную логику (stores, composables, services, guards).

### Mobile-first (ГЛАВНЫЙ приоритет)

- Проектировать от **360px**; Tailwind — базовые классы для мобильного, `sm:/md:/lg:` только для
  расширения на планшет/desktop. Никакого desktop-first.
- Каждый экран проектировать и проверять **сначала на мобильном**, а не «уменьшенный desktop».
- Современные Android/iOS браузеры; без горизонтального скролла.
- Основные действия — **одной рукой** (нижняя часть экрана), большие тач-цели (≥ 44px).
- iPhone safe areas: `viewport-fit=cover` + `env(safe-area-inset-*)`.
- PWA: установка на домашний экран (manifest, иконки, service worker); живое состояние игры и
  `/api/auth/*` service worker не кэширует.
- Навигация: **Игра · Статистика · Клуб · Турниры** (таб-бар на мобильном, сайдбар на `md+`).
  «Клуб» — интерактивная инфографика кэш-игр по всей истории (`docs/club.md`).

### UX/UI

Дизайн-система — та же, что в `../pool` (`../pool/frontend/DESIGN.md`), обязательна для любых
изменений UI: только тёмная тема, токены цветов (сукно-смарагд `primary`, золото `gold`,
`destructive` для минуса), шрифт Geist, иконки `lucide-vue-next`, примитивы
`BaseCard`/`StatCard`/`PlayerAvatar`/`SegmentedControl`, подтверждения — `BottomSheetConfirm`.
Фон входа и кабинета — фото стола `images/poker-table*.webp`. Положительный итог — `primary`,
отрицательный — `destructive`.

---

## Текущее состояние и миграция

Код сейчас **не** соответствует целевому стеку. Переносить по частям, без «большого взрыва»:

| Сейчас | Цель |
|---|---|
| Плоский backend (`api/`, `commands/`, `domain/`) в корне; `frontend/` уже отдельно | `backend/` + `frontend/` |
| `requirements.txt` + `pip` (Python 3.14 в `Dockerfile`) | `uv` + `pyproject.toml` (Python 3.14) |
| `python-telegram-bot` 22 | aiogram 3 |
| SQLAlchemy sync, declarative, `create_all` без миграций | async, imperative mapping, Alembic |
| `config.json` | `pydantic-settings` + `.env` |
| Правила кэш-игры продублированы: `commands/player_actions.py` (бот) и `domain/service/cash_game_service.py` (веб) | один use case для бота и REST |
| `unittest` (`make test`) | pytest |

Правила на переходный период:

- Новый backend-код — сразу по целевым конвенциям (типизация, слои, тесты); старый не переписывать
  попутно без задачи.
- Меняешь правило игры — меняй **оба** места (бот и `cash_game_service.py`), пока они не объединены.
- Текущие команды: тесты — `make test PYTHON=<python 3.14>`; API — `uvicorn asgi:app --port 8000`
  (отдаёт собранный `frontend/dist` на `/app/`); бот — `python bot_main.py`.
- Frontend (из `frontend/`): `npm ci`, `npm run dev` (Vite на :5173, `/api` проксируется на
  `DEV_API_TARGET`), `npm run build`, `npm test`, `npm run lint`. После изменений фронта — `npm run build`,
  иначе uvicorn отдаёт старую сборку.
- Тест `test_polling_creates_event_loop_on_python314` проходит только на Python 3.14.

---

## Язык

Общение, комментарии, документация — на русском; идентификаторы кода и commit-сообщения — на английском.
