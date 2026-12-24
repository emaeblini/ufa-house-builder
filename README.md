# Ufa House Builder

Учебный проект сайта застройщика частных домов в Уфе и Уфимском районе. Каталог с фильтрами, портфолио, форма заявки и админ-панель для управления домами, фотографиями и заявками.

https://ufadomgroup.ru

## Технологии

- Python, FastAPI, Uvicorn — серверная часть.
- SQLite, SQLAlchemy — база данных.
- Jinja2, HTML, CSS, JavaScript — интерфейс сайта.
- Яндекс Карты — отображение объектов и поиск адресов.
- pytest — тестирование.

## Анализ рынка

Анализ рынка частных домов и потенциальной аудитории представлен в `analysis.ipynb`.

Данные в папке `data/`:

- `housing_market.csv` — строительство жилья в Башкортостане.
- `population_ufa.csv` — население Уфы и Уфимского района.
- `buyer_preferences.csv` — предпочтения покупателей.
- `search_channels.csv` — способы поиска недвижимости.
- `search_demand.csv` — модель поискового спроса.
- `audience_scenarios.csv` — оценка потенциальной аудитории.

Для анализа использованы открытая статистика и данные опросов. Поисковый спрос и оценка аудитории являются расчётными и частично сгенерированными.

## Структура проекта

- `app/` — серверная часть.
  - `main.py` — запуск приложения.
  - `database.py`, `models.py` — подключение к БД и модели таблиц.
  - `core.py` — настройки, шаблоны и проверка токенов форм.
  - `validation.py` — проверка данных форм.
  - `routers/` — маршруты сайта и админ-панели.
- `templates/` — HTML-шаблоны.
- `static/` — стили, скрипты и фотографии (`uploads/` — загруженные фото).
- `data/`, `analysis.ipynb` — анализ рынка.
- `tests/` — тесты.
- `site.db` — база данных.

## Установка зависимостей

Python 3.11 или новее. Команды для PowerShell выполнять из корня проекта.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### PyCharm

1. File → Settings → Python Interpreter → Add Interpreter → Add Local Interpreter.

2. Выбрать существующее окружение .venv\Scripts\python.exe.

3. Установить зависимости через терминал PyCharm.

### Для работы с тестами вместо `requirements.txt` установить:

```powershell
pip install -r requirements-dev.txt
```

## Настройка

Скопировать `.env.example` в `.env`, если файл ещё не создан:

```powershell
Copy-Item .env.example .env
```

Заполнить параметры:

- `SITE_NAME`, `CONTACT_PHONE`, `CONTACT_EMAIL` — название и контакты компании.
- `ADMIN_PASSWORD` — пароль для входа в админ-панель.
- `SESSION_SECRET` — ключ подписи сессионных cookie.
- `COOKIE_SECURE` — `0` для локального запуска по HTTP, `1` для HTTPS.

Для получения ключа сессии выполнить:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Записать полученное значение в `SESSION_SECRET`.

В корне проекта должен находиться файл `site.db` с готовой структурой таблиц. База при запуске не создаётся.

### Яндекс Карты

Для работы карт указать ключи из кабинета разработчика Яндекса

- `YANDEX_MAPS_KEY` — JavaScript API.
- `YANDEX_SUGGEST_KEY` — API Геосаджеста.
- `YANDEX_GEOCODER_KEY` — API Геокодера.

## Запуск

```powershell
uvicorn app.main:app
```

- Сайт: http://localhost:8000
- Админ-панель: http://localhost:8000/admin/login

## Тестирование

```powershell
python -m pytest
```
