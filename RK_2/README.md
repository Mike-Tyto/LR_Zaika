# CVE Analytics — Streamlit-приложение для анализа CVE-инцидентов

Многопользовательское веб-приложение на **Streamlit** для анализа данных об
уязвимостях CVE за 2014–2026 гг. Содержит три страницы: **вход/регистрация**,
**настройки фильтров** и **аналитика** с KPI, таблицей, визуализациями и
экспортом CSV.

## Стек

- Python ≥ 3.10
- Streamlit ≥ 1.36 (`st.navigation` / `st.Page`)
- pandas, plotly, bcrypt
- SQLite — учётные записи и пользовательские настройки

## Установка и запуск

```bash
# 1) зависимости
pip install -r requirements.txt
# 2) данные — положите CSV в data/
# 3) запуск
streamlit run app.py
```

Откройте `http://localhost:8501`. БД `storage/users.db` создастся
автоматически при первом запуске.

Рекомендуется venv:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Структура проекта

```
cve-analytics/
├── app.py                      точка входа
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml             тема
├── data/
├── storage/
│   └── users.db                SQLite
└── modules/
    ├── __init__.py             
    ├── auth.py                 регистрация/вход/выход, bcrypt, SQLite
    ├── settings.py             страница настроек, save/load в БД по пользователю
    ├── analytics.py            KPI, таблица, 4 визуализации, экспорт CSV
    ├── data_loader.py          @st.cache_data: загрузка CSV + валидация
    └── filters.py              применение фильтров + человекочитаемое описание
```

## Страницы

### 1. Регистрация / вход

- **Регистрация:** логин (3–32 символа, `A-Za-z0-9_.-`), e-mail, пароль (≥ 8
  символов) + подтверждение. Пароли хранятся как **bcrypt**-хэши.
- **Вход:** проверка логина/пароля через `bcrypt.checkpw`.
- **Уникальность логина** — `PRIMARY KEY` в `users`.
- Без входа страницы «Настройки» и «Аналитика» недоступны: `app.py` вызывает
  `st.stop()` до отрисовки навигации.
- Кнопка **«Выйти»** в сайдбаре очищает `st.session_state` и перерисовывает
  страницу.

### 2. Настройки

Настраиваются и сохраняются в `st.session_state` + `user_settings` в SQLite:

- **Годы** (мультиселект 2014–2026); если пусто — берутся все доступные.
- **Типы атак** — уникальные значения из CSV за выбранный год.
- **Severity** — `Critical / High / Medium / Low / None`.
- **Attack vector** — `Network / Adjacent / Local / Physical`.
- **CVSS** — слайдер `0.0 … 10.0`, шаг `0.1` (диапазон `[min, max]`).
- **Отрасль-цель**, **страна-атакующий** — фасеты из данных.
- Чекбоксы: **только `exploit_available = Yes`**, **только `status = Exploited`**.
- **«Сохранить»** — пишет настройки в БД (привязка к логину) и в `session_state`.
- **«Сбросить»** — возвращает дефолты (пустые фильтры, CVSS `0–10`) и
  сохраняет их в БД.

При следующем входе под тем же логином настройки подтянутся из БД.

### 3. Аналитика

- **KPI-метрики** (5 карточек): число инцидентов, средний CVSS, число
  `Critical`, сумма `affected_hosts`, число `Exploited`.
- **Интерактивная таблица** отфильтрованных данных (`st.dataframe`):
  `cve_id`, `date`, `attack_type`, `vendor`, `product`, `cvss_score`,
  `severity`, `attack_vector`, `target_sector`, `attacker_country`,
  `affected_hosts`, `status`, `exploit_available`.
- **Скачивание CSV** через `st.download_button` (UTF-8 BOM, чтобы Excel
  открывал без кракозябр).
- **4 визуализации Plotly** (в табах):
  1. **Динамика** — число уязвимостей по месяцам.
  2. **Типы атак** — bar chart + **pie по severity**.
  3. **Топ-10 вендоров** — горизонтальный bar.
  4. **Тепловая карта** `attack_type × target_sector` (`px.density_heatmap`).
- **Активные фильтры** — в `st.expander` + `st.caption` («фильтры: …»).
- Пустые выборки не «роняют» страницу: показывается `st.warning` /
  `st.info`.

## Требования к данным

Каждый CSV в `data/` — данные за один год. **Обязательные колонки:**

```
cve_id, date, attack_type, vendor, product,
cvss_score, severity, attack_vector,
access_complexity, privileges_required, user_interaction,
confidentiality_impact, integrity_impact, availability_impact,
attacker_country, target_sector, affected_hosts,
status, exploit_available
```

Поддерживаемые имена файлов (ищутся по порядку):

1. `cyberattacks_cve_YYYY.csv` ← основной формат
2. `cve_YYYY.csv`
3. `YYYY.csv`
4. `CVE-YYYY.csv`

## Обработка ошибок

- **Отсутствующий файл за год** → `load_year` возвращает пустой `DataFrame` и
  текст ошибки; `analytics.py` выводит его через `st.warning` и продолжает
  работу.
- **Битый CSV / нет обязательных колонок** → та же схема: предупреждение, а не
  падение.
- **Пустая выборка после фильтров** → `st.warning` «По выбранным фильтрам
  ничего не найдено».
- **Нет ни одного CSV** → на странице «Аналитика» `st.error` с подсказкой
  положить файлы в `data/`.
- **`date` / `cvss_score` / `affected_hosts` с «грязными» значениями** —
  приводятся через `pd.to_datetime(..., errors="coerce")` и
  `pd.to_numeric(..., errors="coerce")`.

## Кэширование

- `@st.cache_data` на `load_year`, `load_years`, `available_years`,
  `facet_values` — повторные запросы к тем же годам/колонкам не перечитывают
  диск.
- Сбросить кэш — через меню Streamlit → **Clear cache**, или изменить
  CSV-файл (Streamlit не отслеживает изменения файлов автоматически).

## Чек-лист по заданию

- [x] Регистрация: логин, e-mail, пароль + подтверждение
- [x] Хэширование паролей (bcrypt) в SQLite
- [x] Валидация: длина пароля, совпадение, уникальность логина, формат e-mail
- [x] Вход/выход, guard `st.session_state` на всех страницах
- [x] Настройки: годы, типы атак, severity, attack_vector, CVSS-слайдер,
      сектор, страна, чекбоксы `exploit_available` / `status`
- [x] Сохранение настроек в БД с привязкой к пользователю + сброс к дефолтам
- [x] KPI (5 метрик)
- [x] Интерактивная таблица + `st.download_button` (CSV)
- [x] 4 визуализации Plotly: динамика, типы атак (+pie severity), топ-10
      вендоров, тепловая карта `attack_type × target_sector`
- [x] Отображение активных фильтров (`st.expander` / `st.caption`)
- [x] `@st.cache_data` на загрузку данных
- [x] Многостраничность через `st.navigation` / `st.Page` (Streamlit ≥ 1.36)
- [x] Структура по модулям: `auth.py`, `settings.py`, `analytics.py`,
      `data_loader.py`, `filters.py`, `app.py`
- [x] `requirements.txt`
- [x] Устойчивость к пустым выборкам, отсутствующим файлам, неверным форматам