# Модульная банковская система на Python

Лабораторная работа: консольное приложение «Банковская система», разбитое на
независимые модули (плагины). Ядро (`core`) не знает ни об одном конкретном
модуле — модули общаются только через **шину событий** (`EventBus`) и **реестр
сервисов** (`Registry`) по **протоколам** (`typing.Protocol`).

## Стек

- Python ≥ 3.11 (`tomllib` из стандартной библиотеки)
- `pydantic` ≥ 2.6 — валидация payload событий и входных данных
- `logging` — вместо `print` (консоль + файл `bank.log`)
- `pytest` — тесты
- `import-linter` — контроль изоляции `core` от `bank_modules` (опционально)

## Установка и запуск

```bash
pip install -e .
pip install pytest

python -m host.main
```

Логи пишутся в `bank.log` и дублируются в `stderr`. Уровень и формат задаются
в `config.toml` в секции `[logging]`.

## Запуск тестов

```bash
python -m pytest -v
```

Ожидаемый вывод — `5 passed`:

- `test_isolation.py::test_core_does_not_import_bank_modules` — `core` не
  импортирует `bank_modules` (AST-разбор);
- `test_accounts.py::test_open_and_balance`, `test_debit_more_than_balance` —
  открытие счёта, `credit`/`debit`, отказ при нехватке средств;
- `test_transfers.py::test_transfer_between_accounts_with_fee` — перевод с
  комиссией;
- `test_transfers.py::test_transfer_rejected_by_limit` — отказ по дневному
  лимиту (`limits` подписан на `transfer.requested` и бросает `OperationRejected`).

## Принципы, которые демонстрирует проект

| Принцип | Где видно |
|---|---|
| **SRP** — один модуль = одна причина для изменения | `deposits` только пополняет, `withdrawals` только снимает, `fees` только считает комиссии |
| **DIP** — зависимость от абстракций | модули общаются через `Protocol` (`AccountsAPI`, `AuthAPI`, `Repository`, `Notifier`, `OperationRecord`) из `core/protocols.py` |
| **Слабая связанность** | нет ни одного `import` между бизнес-модулями; `transfers` не знает про `fees/limits/fraud` — публикует `transfer.requested` в шину |
| **Высокая связность** | код каждой «фичи» лежит в своей папке, всё остальное для неё — чёрный ящик |
| **Плагинность** | модули загружаются через `entry_points` (`bank.modules` в `pyproject.toml`), с fallback на явный список в `host/main.py` |
| **Событийное взаимодействие** | `core/events.py::EventBus` — `publish` / `subscribe` |
| **Изоляция ядра** | `core` не импортирует `bank_modules` (тест + `.importlinter`) |

## Архитектура

```
host/main.py
    │
    ├── читает config.toml
    ├── load_modules(order, fallback)   ← entry_points + fallback
    └── init_modules(modules, ctx)      ← ctx = ModuleContext(bus, registry, cli, cfg)
            │
            ├── persistence  → регистрирует Repository
            ├── auth         → регистрирует AuthAPI
            ├── accounts     → регистрирует AccountsAPI
            └── остальные    → подписываются на события / регистрируют команды
```

Ключевая идея: `core` знает только про `BankModule` (`initialize(ctx)`) и
`ModuleContext` (даёт `bus`, `registry`, `cli`, `config`). Всё остальное —
сменные плагины.

## Список модулей

### Базовые (9/9)

| Модуль | Ответственность |
|---|---|
| `core` | контракты, `EventBus`, `Registry`, `CommandRegistry`, `ModuleContext`, Pydantic-схемы |
| `auth` | регистрация/вход, роли `client`/`admin`, сессия |
| `accounts` | открытие/закрытие счёта, баланс, типы `current`/`savings` |
| `deposits` | пополнение |
| `withdrawals` | снятие с проверкой баланса и лимитов |
| `transfers` | переводы между счетами + комиссия через событие `fee.calculate` |
| `reports` | история операций, `statement <id> [csv\|json]` |
| `notifications` | лог-нотификатор, подписан на `user.registered`, `account.opened`, `money.*`, `transfer.*` |
| `persistence` | `memory` / `json` / `sqlite`, выбирается в `config.toml` |

### Дополнительные (6/14, минимум — 4)

| Модуль | Ответственность |
|---|---|
| `fees` | комиссия за перевод (`transfer_percent`, `min_fee`) |
| `limits` | дневной/месячный лимит на депозит/снятие/перевод |
| `fraud_control` | блокировка крупных сумм и частых операций, публикует `fraud.detected` |
| `bonus_points` | кэшбэк за пополнения и переводы, команда `points` |
| `audit_log` | пишет все ключевые события в `logging` (AUDIT) |
| `analytics` | счётчики и суммы, команда `stats` |

## Выполненные пункты расширенного функционала

- [x] Роли: `client` / `admin` (`auth`, `AuthAPI.require_role`)
- [x] Комиссии за переводы (`fees`)
- [x] Дневные и месячные лимиты (`limits`)
- [x] Блокировка подозрительных операций (`fraud_control`)
- [x] Кэшбэк и бонусы (`bonus_points`)
- [x] Аудит действий (`audit_log`)
- [x] Аналитика операций (`analytics`)
- [x] Экспорт выписки в CSV/JSON (`reports`)
- [ ] Мультивалютность и конвертация (`currency`)
- [ ] Накопительные счета с процентами (`savings`)
- [ ] Кредиты с графиком платежей (`credits`)
- [ ] Отложенные и периодические платежи (`scheduler`)
- [ ] Админ-панель (`admin`)
- [ ] Откат операции (reversal) через событие

## События

Минимальный набор из задания реализован полностью. Ключевые:

| Событие | Публикует | Слушают |
|---|---|---|
| `user.registered` | `auth` | `notifications`, `audit_log` |
| `user.logged_in` | `auth` | `audit_log`, `fraud_control` |
| `account.opened` / `account.closed` | `accounts` | `notifications`, `reports`, `audit_log` |
| `deposit.requested` | `deposits` | `limits`, `fraud_control` |
| `money.deposited` | `deposits` | `notifications`, `reports`, `audit_log`, `bonus_points` |
| `withdrawal.requested` | `withdrawals` | `limits`, `fraud_control` |
| `money.withdrawn` | `withdrawals` | `notifications`, `reports`, `analytics`, `audit_log` |
| `transfer.requested` | `transfers` | `limits`, `fraud_control`, `fees` |
| `fee.calculate` | `transfers` | `fees` (возвращает `fee` через payload) |
| `transfer.completed` | `transfers` | `notifications`, `reports`, `bonus_points`, `analytics`, `audit_log` |
| `transfer.rejected` | `transfers` | `notifications`, `audit_log` |
| `fee.charged` | `transfers` | `reports` |
| `fraud.detected` | `fraud_control` | `audit_log` |

Все payload валидируются Pydantic-схемами из `core/schemas.py`. Если
payload невалиден — подписчик падает с `pydantic.ValidationError` ещё до
обработки бизнес-логики.

## CLI-команды

```
register <login> [client|admin]     зарегистрировать пользователя
login <login>                       войти
logout                              выйти
whoami                              текущий пользователь

open [current|savings] [RUB]        открыть счёт
close <account_id>                  закрыть счёт (только с нулевым балансом)
accounts                            мои счета
balance <account_id>                баланс по счёту

deposit <account_id> <amount>       пополнить
withdraw <account_id> <amount>      снять
transfer <from> <to> <amount>       перевести

statement <account_id> [csv|json]   выписка (по умолчанию — в консоль)
points <account_id>                 бонусы по счёту
stats                               общая статистика

help                                список команд
exit                                выход
```

## Пример сессии

```
bank> register alice
bank> login alice
bank> open current RUB
bank> deposit 1a2b3c4d 5000
bank> open current RUB
bank> transfer 1a2b3c4d e5f6a7b8 300
bank> statement 1a2b3c4d json
bank> points 1a2b3c4d
bank> stats
bank> exit
```

При этом в `bank.log` появятся строки `AUDIT ...`, `NOTIFY ...`,
`bonus ... += ...` — всё через `logging`, не через `print`.

## Структура проекта

```
LR_5/
├── pyproject.toml          # пакет, entry_points, pytest config
├── config.toml             # logging, порядок модулей, настройки fees/limits/fraud/bonus
├── README.md
├── .importlinter
├── bank.log                # создаётся при запуске
├── src/
│   ├── core/               # ядро (не импортирует bank_modules!)
│   │   ├── events.py       # EventBus, OperationRejected
│   │   ├── module.py       # BankModule, ModuleContext
│   │   ├── protocols.py    # AccountsAPI, AuthAPI, Repository, Notifier, OperationRecord
│   │   ├── registry.py     # Registry — сервисы по протоколам
│   │   ├── loader.py       # entry_points + fallback
│   │   ├── cli.py          # CommandRegistry
│   │   └── schemas.py      # Pydantic-схемы событий
│   ├── bank_modules/
│   │   ├── persistence/    # memory | json | sqlite
│   │   ├── auth/           # register/login, роли
│   │   ├── accounts/       # open/close/balance, debit/credit
│   │   ├── deposits/
│   │   ├── withdrawals/
│   │   ├── transfers/
│   │   ├── reports/        # statement <id> [csv|json]
│   │   ├── notifications/  # LogNotifier
│   │   ├── fees/
│   │   ├── limits/
│   │   ├── fraud_control/
│   │   ├── bonus_points/
│   │   ├── audit_log/
│   │   └── analytics/
│   └── host/
│       └── main.py         # точка входа
└── tests/
    ├── test_isolation.py
    ├── test_accounts.py
    └── test_transfers.py
```


## Конфигурация

`config.toml`:

```toml
[logging]
level = "INFO"
file = "bank.log"
format = "%(asctime)s %(levelname)-8s %(name)-25s %(message)s"

[modules]
order = [
  "persistence", "notifications", "auth", "accounts",
  "deposits", "withdrawals", "transfers", "reports",
  "limits", "fees", "fraud_control", "bonus_points",
  "audit_log", "analytics",
]

[persistence]
backend = "memory"
path    = "bank_data.json"

[fees]
transfer_percent   = 0.5
withdrawal_percent = 0.3
min_fee            = 1.0

[limits]
daily_limit   = 100000.0
monthly_limit = 1000000.0

[fraud_control]
max_single_operation      = 50000.0
max_operations_per_minute = 5

[bonus_points]
deposit_rate  = 0.01
transfer_rate = 0.005
```

Хотите сохранять состояние между запусками — поставьте
`[persistence] backend = "json"` (или `"sqlite"`).

## Как добавить новый модуль

1. Создать `src/bank_modules/<name>/__init__.py` с классом:

   ```python
   class MyModule:
       name = "my_module"
       def initialize(self, ctx: ModuleContext) -> None:
           ctx.bus.subscribe("some.event", self._on_event)
           ctx.registry.register(SomeAPI, service)
           ctx.cli.register("mycmd", self._cmd, "mycmd — описание")

   def module() -> MyModule:
       return MyModule()
   ```

2. Добавить имя в `[modules] order` в `config.toml`.
3. Добавить в `[project.entry-points."bank.modules"]` в `pyproject.toml`
   (или в `FALLBACK_MODULES` в `host/main.py` — если `pip install -e .`
   не перезапускали).
4. Переустановить пакет: `pip install -e .` — чтобы новые entry_points
   попали в метаданные.

Ни один существующий модуль при этом не правится.

## Полезные ссылки

- [PEP 544 — Protocols](https://peps.python.org/pep-0544/)
- [importlib.metadata — entry points](https://docs.python.org/3/library/importlib.metadata.html#entry-points)
- [Pydantic v2 docs](https://docs.pydantic.dev/latest/)
- [import-linter](https://import-linter.readthedocs.io/)
- [pytest docs](https://docs.pytest.org/)