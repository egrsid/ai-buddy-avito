# Отчёт о покрытии прикладного кода

Все четыре компонента измерены 21 ноября 2026 на общем дереве интеграции штатными
component runners. Сохранены исходные профили и [SHA-256 исходников](source-manifest.json).
В путях отчётов локальный корень заменён на относительные пути. Проверка нормализует
CRLF из Windows-checkout к LF, как в репозитории.

| Компонент | Покрытые / учитываемые строки | Line coverage | Инструмент / исходный отчёт |
|---|---|---|---|
| Backend | 3076 / 3710 | **82,91%** | Go `test -race -coverpkg=./internal/...` + [line profile](backend.coverprofile) |
| AI | 3363 / 3470 | **96,92%** | pytest-cov / [Cobertura XML](ai.xml) |
| Corporate mock | 201 / 205 | **98,05%** | pytest-cov / [Cobertura XML](mock.xml) |
| Frontend | 1849 / 1932 | **95,70%** | Vitest v8 / [JSON summary](frontend-summary.json), [LCOV](frontend-lcov.info) |

Все четыре компонента превышают требование кейса **>80%**; независимый gate проекта —
**≥82%**. [Машинная сводка](summary.json) сопоставляется с исходными профилями.
Проценты не усредняются между компонентами; denominators и exclusions не менялись.

## Воспроизвести пересчёт сохранённых данных

```sh
uv sync --frozen
uv run --frozen python -m scripts.verify_coverage
```

Проверка отклоняет изменённый измеренный исходник, несовпадение raw report/summary
или недостаточное покрытие любого компонента. Это пересчёт сохранённого измерения,
а не новый запуск тестов. Для нового измерения выполните [component runners](../testing.md).

## Область измерения

- Go: бизнес-модули `backend/internal/...`; stdlib/зависимости, tests и `cmd/api` wiring
  не входят. Statement blocks консервативно переводятся в строки существующим
  [алгоритмом](../../scripts/go_coverage.py): строка с несколькими блоками покрыта,
  только если выполнены все блоки.
- Python: `app` и `corporate` независимо; исключены tests, `__init__.py` и startup
  `main.py`, как задано в [pyproject.toml](../../pyproject.toml).
- Frontend: `src/**/*.{ts,tsx}`, кроме entrypoint `main.tsx`, tests и деклараций типов;
  правила в [vite.config.ts](../../frontend/vite.config.ts).
- Общие orchestration scripts, зависимости и сгенерированные файлы не выдаются
  за прикладное покрытие этих четырёх компонентов; shared tooling имеет свои tests.

## Сопутствующие проверки

Порог и границы покрытия сохранены. Go проверен с race detector на отдельной тестовой БД. Сценарии Playwright и живого провайдера учитываются отдельно от
component coverage. Команды и требования к стендам приведены в [проверках](../testing.md).
