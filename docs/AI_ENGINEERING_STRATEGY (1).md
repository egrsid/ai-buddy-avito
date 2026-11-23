# AI Engineering Strategy

**Проект:** Avito AI-buddy — Hack&Change 2026  
**Версия:** 2.1 · TL scope correction
**Дата:** 12 ноября 2026  
**Статус:** AI implementation reference; продуктовые требования — Product Spec v2
**Рекомендуемый путь:** `docs/AI_ENGINEERING_STRATEGY.md`

---

## 1. Назначение

Этот документ фиксирует технические решения для AI-подсистемы Avito AI-buddy и служит основой для актуализации рабочего плана AI Engineer.

Он описывает:

- выбор LLM и резервных моделей;
- архитектуру RAG;
- интеграцию LLM с backend;
- безопасную обработку корпоративных данных;
- structured output и tool calling;
- тестирование качества, стоимости и производительности;
- приоритеты и зависимости инженерных задач.

Документ предназначен для реализации проекта, а не для презентации исследования.

### Источники решений

1. [Product Spec v2](product/specification.md) и [replanning brief](../CODEX_PROJECT_REPLAN.md) — утверждённый scope Engineering Onboarding & Feedback Loop.
2. [Architecture](../ARCHITECTURE.md), [AI design](architecture/ai-design.md), [AI integration policy](architecture/ai-integration-policy.md) — границы и протоколы.
3. [Восемь SDD](features/README.md), [backlog](team/backlog.md) и [AI handoff](team/assignments/ai-engineer.md) — задачи, владельцы и приёмка.

Прежняя ссылка на `AVITO_AI_BUDDY_PRODUCT_SPEC.md` удалена: такого файла в репозитории нет.
Упомянутые в исходной редакции `Авито_кейс.pdf`, `Avito AI deep research.docx`,
`созвоны.docx` и `Выбор LLM для Avito AI.docx` не предоставлены в репозитории;
их пересказ не подтверждает требования или текущие возможности провайдера.

При противоречии между идеями из исследований и утверждённой продуктовой спецификацией приоритет имеет product spec.

**Этот документ заменяет предыдущие предварительные рекомендации, в которых YandexGPT предлагался как основной LLM.**

TL-правка 12.11.2026 закрывает только вопросы AI Engineer о DB/repository scope,
feedback loop и ответственности за live LLM. Исследовательские сведения о моделях,
ценах и API ниже сохранены как непроверенные кандидаты для RP-AI-02; они не означают
подключение, оплаченный доступ или готовность MVP. Другие integration/review findings
этой правкой не закрываются.

---

## 2. Ключевое архитектурное решение

Avito AI-buddy не должен быть автономным AI-агентом, который самостоятельно принимает решения о доступах и изменяет состояние корпоративных систем.

Целевая архитектура:

**Deterministic backend + ACL-aware RAG + LLM reasoning + validated actions + human handoff.**

Распределение ответственности:

| Компонент | Ответственность |
|---|---|
| Go backend | Авторизация, ACL, состояния onboarding, бизнес-правила, выполнение действий, аудит |
| Python AI service | RAG, интеграция LLM, обработка естественного языка, structured output |
| PostgreSQL | Документы, метаданные, состояния, аудит |
| pgvector | Векторный поиск |
| Redis | Опциональное кеширование |
| React / TypeScript | Пользовательский интерфейс |
| Mock enterprise API | Имитация корпоративных действий |

**Принцип:** LLM предлагает и объясняет. Backend проверяет и выполняет.

---

## 3. Продуктовый scope

### Один обязательный путь P0

Цель → разрешённое действие → доверенная проверка → blocker/диагностика → buddy →
повторяющаяся проблема → Knowledge Gap Candidate → review человеком.
Ни RAG, ни отправленная заявка сами по себе не завершают P0.

Обозначения S1–S4 ниже — локальные названия частей этого пути, не возврат старого
scope из четырёх независимых сценариев. Критерии задаёт [Product Spec §4–8](product/specification.md).

**S1. Context-aware documentation assistant**

Пользователь задаёт вопрос об инженерной документации, внутренних процессах или терминах.

Система должна:

- искать информацию в разрешённых документах;
- учитывать контекст пользователя;
- возвращать объяснение;
- показывать проверяемые ссылки на источники;
- признавать отсутствие достаточных данных.

**S2. Interactive onboarding**

Пользователь видит текущий этап адаптации, зависимости, выполненные шаги и блокеры.

LLM объясняет состояние, но не является источником истины о прогрессе.

**S3. Test DB access and trusted verification**

Пользователь получает доступ к синтетической тестовой БД команды и проверяет подключение.
Это ресурс отдельного corporate mock, не внутренняя PostgreSQL приложения.

Система:

1. Go выбирает разрешённый утверждённый JSON journey и проверяет mock IAM.
2. Если grant отсутствует, AI формирует draft ресурса, роли и основания; уточняет недостающие поля.
3. Go валидирует draft и права, подставляет actor из сессии; React показывает точный preview.
4. Intern явно подтверждает отправку; Go идемпотентно создаёт mock-заявку.
5. Отдельный scoped access_approver одобряет или отклоняет её; intern и таймер не выдают доступ.
6. После approval Go повторно читает IAM grant. Approved без grant означает ожидание.
7. Intern запускает фиксированный безопасный DB check без произвольного SQL/DSN.
8. Ошибка `DB_SSL_REQUIRED` сохраняется Go как check/blocker/friction; AI объясняет следующий допустимый шаг.
9. После buddy и настройки `ssl_mode=require` выполняется повторная проверка.
   Только trusted passed result вместе с актуальным grant позволяет Go выставить verified.

**S4. Human handoff**

AI готовит диагностику goal/step/checks/errors/attempts/instructions и гипотезу.
Go проверяет пересечение ACL intern/buddy, показывает точный snapshot и отправляет
его только после подтверждения intern. Ответ назначенного buddy не заменяет DB recheck.

### Reverse Onboarding — обязательное продолжение P0

- Go группирует friction по `journey_id + step_id + error_code` в разрешённой team/resource области.
- Порог — два разных стажёра: intern-a и intern-b команды A получают `DB_SSL_REQUIRED` на одном шаге.
  Много попыток одного intern и повторы доставки не достигают порога повторно.
- Go дедуплицирует события и создаёт один Knowledge Gap Candidate на группу.
- Python получает только безопасный агрегат и готовит гипотезу пробела/исправления;
  не получает IDs людей, сырые логи, PII или всю переписку. Повтор ошибки не доказывает дефект инструкции.
- При AI-сбое остаётся минимальная детерминированная карточка Go для review.
- Scoped documentation_owner рассматривает шаг, версию инструкции, код ошибки, distinct count и гипотезу.
  Accepted не публикует изменения; resolved требует ссылки на проверенную человеком новую версию.

Четыре P0-роли: intern, buddy, access_approver, documentation_owner; HR вне MVP.
Intern-c команды B, другой ресурс и restricted documents проверяют отрицательные ACL.
[Reverse Onboarding SDD](features/reverse-onboarding/spec.md), [demo A/B/C](product/demo.md).

### Вне обязательного MVP

- автономное выполнение произвольных действий;
- доступ к реальным корпоративным системам;
- обучение собственной LLM;
- сложный multi-agent framework;
- полноценная HR-функциональность;
- автоматическое изменение корпоративной документации;
- репозиторный сценарий как замена обязательному DB journey;
- live LLM/embeddings и расширенный RAG как условие готовности offline P0 (это RP-AI-02/P1).

---

## 4. Выбор основной LLM

### 4.1. Принятое направление

**Основной кандидат: GigaChat 3.5 Reasoning через Cloud.ru.**

Модель из исследования:

`ai-sage/GigaChat3.5-432B-A28B-Reasoning`

Точный идентификатор для API необходимо получить из актуального каталога Cloud.ru, а не предполагать, что название model card полностью совпадает с API model ID.

### Почему эта модель

1. Сильный профиль русского языка и инженерных инструкций.
2. Поддержка structured output и function calling.
3. Длинный контекст — около 262K токенов.
4. Размещение как внутренней модели Cloud.ru.
5. Российский коммерческий API и рублёвая тарификация.
6. Конкурентоспособная стоимость генерации.
7. Открытые веса под MIT-лицензией, позволяющие рассмотреть собственное размещение в будущем.

Параметры модели из исследования:

- 432B параметров суммарно;
- около 28B активных параметров;
- контекст около 262K;
- поддержка instruction following, reasoning и tool use.

**Важное ограничение:** собственное размещение этой модели не является задачей MVP. Пример инфраструктуры из model card использует восемь H100.

### 4.2. Топ-5 моделей из исследования

| Место | Модель | Размещение | Input / Output, ₽ за 1M токенов | Роль |
|---|---|---|---|---|
| 1 | GigaChat 3.5 Reasoning | Cloud.ru, внутренняя | 96,22 / 288,60 | Primary |
| 2 | Alice AI LLM | Yandex AI Studio | Проверять текущий тариф | Независимый provider fallback |
| 3 | DeepSeek V4 Pro | Cloud.ru, внутренняя | 183 / 732 | Сложные инженерные вопросы |
| 4 | GLM-5.1 | Cloud.ru, внутренняя | 198,86 / 829,60 | Альтернативный кандидат |
| 5 | Qwen3.5-397B-A17B | Cloud.ru, внутренняя | 915 / 1085,80 | Альтернатива, в том числе для оценки self-host |

Цены приведены по исследованию на 12.11.2026 и должны быть перепроверены перед подключением API.

**Ограничение данных:** сопоставимых публичных измерений latency именно на российских endpoint для этих моделей исследование не обнаружило.

Поэтому нельзя утверждать, что GigaChat быстрее или медленнее остальных без собственного тестирования.

### 4.3. Дополнительные модели

**Alice AI LLM Flash**

Кандидат для быстрых и недорогих запросов, если основная reasoning-модель создаёт избыточную задержку.

**GigaChat-3-Pro**

Более дешёвый кандидат для простых запросов внутри Cloud.ru.

Тариф из исследования: 73,03 ₽ input и 176,39 ₽ output за 1M токенов.

**Qwen3.6-35B-A3B**

Кандидат для оценки более компактной модели, если появится потребность в другом соотношении цены, качества и требований к инфраструктуре.

---

## 5. Стратегия маршрутизации запросов

Не требуется отправлять каждый запрос в наиболее мощную LLM.

### Tier 0 — Deterministic path

Без LLM обрабатываются:

- получение текущего статуса onboarding;
- отображение выполненных задач;
- проверка прав;
- проверка статуса заявки;
- простые переходы состояния;
- подтверждение действия.

Реализация: Go backend.

### Tier 1 — Normal RAG

Основная модель: GigaChat 3.5 Reasoning.

Сценарии:

- вопросы по документации;
- объяснение терминов;
- разбор инструкций;
- объяснение blockers;
- подготовка структурированных черновиков.

### Tier 2 — Complex engineering reasoning

Кандидат: DeepSeek V4 Pro.

Использовать для сложных случаев, когда это оправдано измерениями:

- противоречащие инженерные инструкции;
- сложные технические зависимости;
- разбор ошибок;
- длинные диагностические контексты.

Не внедрять автоматическую маршрутизацию по сложности до появления тестового корпуса и метрик.

### Provider fallback

При сбое Cloud.ru возможен переход на Alice AI через Yandex AI Studio.

Требования:

- отдельный provider adapter;
- конфигурируемый выбор модели;
- согласованные правила передачи данных;
- ограниченное число retries;
- отсутствие бесконечных повторов.

Если корректный ответ получить не удаётся, система должна предложить human handoff, а не генерировать догадку.

**Приоритет P0:** полный offline/mock путь, включая diagnostics и candidate draft, без сети и ключа.
Live provider и автоматический failover не блокируют P0. После начала SSE нельзя смешивать
live/mock токены: failed и явный retry в обозначенном offline режиме по AI integration policy.

---

## 6. Provider abstraction

Бизнес-логика не должна зависеть от конкретного SDK или названия модели.

Рекомендуемый интерфейс:

```python
from typing import Protocol

class LLMProvider(Protocol):
    async def generate(
        self,
        messages: list,
        response_schema: dict | None = None,
        tools: list | None = None,
    ) -> "LLMResponse":
        ...
```

Cloud.ru подключается через OpenAI-совместимый адаптер `openai` с настроенным base URL;
создавать отдельный framework или менять Go/React/API/data ownership для этого не требуется.
AI Engineer проверяет совместимость выбранного endpoint: auth, streaming, model ID,
structured outputs и tools. Исследовательская рекомендация не считается проверкой API.
Второй provider adapter добавляется только при необходимости в P1.

### Конфигурация

```env
LLM_MODE=live
LLM_BASE_URL=<verified-provider-base-url>
LLM_MODEL=<model-id-from-provider-catalog>
LLM_API_KEY=<secret-in-local-environment-only>
```

Значения ключей и реальный model ID не должны храниться в репозитории.
Это описание настроек, не новая runtime config: сохраняются имена из AI design/.env.example.
Provider timers и pipeline deadline остаются по AI integration policy.

### Кто обеспечивает ключ, окружение и бюджет

**AI Engineer сам ищет и подключает LLM:** получает Cloud.ru account/API key и доступ
к выбранной модели, готовит окружение самой LLM и AI-service adapter, проверяет endpoint,
env, зависимости, ограничения и smoke/evals. Он сообщает доступность, ETA, стоимость и лимит.
TL не является поставщиком ключа или LLM-окружения.

AI Engineer готовит бюджетную оценку и ограничение расходов; TL согласует платные расходы
до spike. Ключ, готовое live-окружение, сумма и дата их доступности пока не подтверждены.
Обещание ключа от TL или фиксированного срока не предполагается. Если нужны средства,
AI Engineer передаёт TL конкретную оценку/лимит и блокер; offline P0 продолжается.
Общий Docker/Compose/CI/root dependency wiring остаётся у TL по входам AI Engineer;
это не переносит на TL получение/настройку самой LLM.

### Нормализованный результат

LLM adapter должен возвращать:

- текст ответа;
- структурированные данные, если запрошены;
- статус завершения;
- model ID;
- usage tokens, если доступно;
- latency;
- нормализованные ошибки.

Все JSON-ответы должны валидироваться на стороне приложения.

---

## 7. RAG-архитектура

Обязательный P0 baseline — воспроизводимые ACL/chunks/lexical retrieval и проверенные
sources без сети/ключа по AI design. Embeddings/hybrid/reranking ниже — кандидаты P1;
они не заменяют DB verification и feedback loop и не являются условием offline P0.

### 7.1. Общая схема

```text
Synthetic documents
        |
        v
Ingestion / Parsing
        |
        v
Metadata + ACL
        |
        v
Semantic chunking
        |
        v
Embedding generation
        |
        v
PostgreSQL + pgvector
        |
        v
User question
        |
        v
Authorized retrieval
        |
        v
Hybrid search
        |
        v
Reranking
        |
        v
Evidence package
        |
        v
LLM generation
        |
        v
Citation + schema validation
        |
        v
User response
```

### 7.2. Документы

Для каждого документа сохранять:

- `document_id`;
- `title`;
- `source`;
- `version`;
- `updated_at`;
- `section`;
- `owner`;
- `acl_groups`;
- `content_hash`.

Для каждого chunk:

- `chunk_id`;
- `document_id`;
- `section_path`;
- `content`;
- `embedding`;
- `metadata`.

### 7.3. Chunking

Использовать структурный chunking:

- по разделам;
- по процедурам;
- по инструкциям;
- по prerequisites;
- с сохранением заголовков и источников.

Не разбивать документы только по фиксированному количеству символов.

Размер chunk и overlap являются параметрами для экспериментов, а не заранее доказанными оптимальными значениями.

### 7.4. Embeddings

**Первый кандидат: BGE-M3.**

Альтернатива: Qwen3 Embedding.

По исследованию Cloud.ru предлагает API для обеих моделей.

Тарифы из исследования:

- `bge-m3`: 0,61 ₽ / 1M embedding tokens;
- `Qwen3-Embedding-0.6B`: 0,854 ₽ / 1M tokens.

Перед реализацией необходимо выбрать между API embeddings и локальным inference с учётом доступности, latency и инфраструктуры.

### 7.5. Vector storage

**Рекомендуемое решение: PostgreSQL + pgvector.**

Причины:

- PostgreSQL соответствует стеку проекта;
- не требуется отдельный сервис;
- удобно хранить метаданные и ACL;
- достаточно для синтетического корпуса MVP.

Qdrant не добавлять без подтверждённой необходимости.

### 7.6. Hybrid retrieval

Использовать:

1. Semantic retrieval через embeddings.
2. Lexical retrieval через PostgreSQL Full Text Search.
3. Объединение результатов через RRF.
4. Reranking разрешённых кандидатов.

Lexical retrieval важен для:

- названий репозиториев;
- сокращений;
- кодов ошибок;
- названий внутренних сервисов;
- точных технических терминов.

PostgreSQL FTS не следует называть BM25 без отдельной реализации BM25.

### 7.7. Reranking

Кандидат: Qwen3 Reranker или multilingual BGE reranker.

По исследованию стоимость Qwen3 Reranker на Cloud.ru составляет около 0,854 ₽ / 1M токенов.

Рекомендуемый начальный эксперимент:

- получить до 20 разрешённых кандидатов;
- выполнить reranking;
- передать 5–10 наиболее релевантных chunks в evidence package.

Эти значения являются стартовыми параметрами для тестирования.

---

## 8. Безопасность и ACL

**ACL — обязательное серверное ограничение, а не инструкция для LLM.**

Правила:

1. Пользователь аутентифицируется на backend.
2. Backend определяет его роли и разрешения.
3. Retrieval применяет ACL до формирования candidate set.
4. Reranker получает только разрешённые chunks.
5. LLM получает только разрешённый evidence package.
6. Ответ не должен раскрывать содержимое или наличие запрещённых документов.
7. Действия повторно авторизуются непосредственно перед выполнением.

Нельзя:

- сначала извлекать все документы и фильтровать их только после генерации;
- просить модель самостоятельно решать, какие документы пользователь вправе видеть;
- использовать system prompt вместо ACL;
- доверять инструкциям, содержащимся в retrieved documents;
- передавать секреты в логи или traces.

Все демонстрационные данные должны быть синтетическими.

---

## 9. Grounded generation

### 9.1. Evidence package

LLM получает только разрешённые фрагменты вместе с идентификаторами источников.

Пример:

```json
{
  "sources": [
    {
      "document_id": "onboarding-001",
      "chunk_id": "chunk-007",
      "title": "Test DB connection guide",
      "version": "2.0",
      "section": "Request procedure",
      "content": "..."
    }
  ]
}
```

### 9.2. Ответ модели

```json
{
  "status": "answered",
  "answer": "Для доступа необходимо создать заявку...",
  "citations": [
    {
      "document_id": "onboarding-001",
      "chunk_id": "chunk-007"
    }
  ],
  "next_action": null
}
```

Допустимые статусы:

- `answered`;
- `insufficient_evidence`;
- `conflicting_sources`;
- `needs_clarification`.

### 9.3. Проверка ответа

Backend или AI orchestration layer должен:

- проверять JSON schema;
- проверять существование citation IDs;
- проверять принадлежность цитат разрешённому evidence;
- отклонять ссылки на несуществующие источники;
- поддерживать безопасный отказ при отсутствии данных.

Важно различать наличие ссылки и фактическую поддержку утверждения источником.

---

## 10. Engineering Readiness Graph

Продуктовая ценность системы не ограничивается поиском документов.

Основная логика:

**Goal → Prerequisites → Trusted Evidence → Blocker → Next Safe Action → Human Handoff → Repeated Friction → Knowledge Gap Candidate → Human Review**

### Представление данных

Для каждого этапа onboarding хранить:

- `goal_id`;
- `prerequisites`;
- `required_evidence`;
- `current_status`;
- `blockers`;
- `available_actions`;
- `escalation_conditions`.

Пример:

```text
Goal: Connect to the synthetic test DB
  Prerequisite: Approved JSON journey and permitted resource
  Access evidence: Trusted IAM grant recheck (approval alone is insufficient)
  Result evidence: Trusted passed DB connection check
  Blocker: DB_SSL_REQUIRED
  Next action: Safe recheck with ssl_mode=require
  Handoff: Previewed ACL-filtered diagnosis for assigned buddy
  Feedback: Two distinct interns -> one candidate -> documentation owner review
```

### Распределение логики

Go backend:

- определяет состояние;
- проверяет зависимости;
- фиксирует evidence;
- разрешает переходы.

LLM:

- объясняет состояние;
- помогает разобраться с блокером;
- формирует следующий безопасный шаг;
- готовит контекст для наставника.

LLM не должна самостоятельно отмечать задачи выполненными без подтверждённого evidence.

---

## 11. Structured actions и tool calling

### 11.1. Принцип

LLM формирует предложение действия, но не выполняет его самостоятельно.

Для S3 использовать следующий процесс:

```text
User request
    |
    v
Intent extraction
    |
    v
Required fields validation
    |
    v
Draft action
    |
    v
User confirmation
    |
    v
Backend ACL check
    |
    v
Mock API execution
    |
    v
Audit + persisted request
    |
    v
Separate scoped approval -> IAM grant recheck -> safe DB check
    |
    v
DB_SSL_REQUIRED -> blocker/friction -> confirmed buddy handoff -> recheck
    |
    v
Second distinct intern -> one candidate -> documentation owner review
```

### 11.2. Структура черновика

Использовать `create_access_request` с `resource_id`, `requested_role`, `reason` и
`additional_fields:{}` из [v2 API](architecture/api-contracts.md) и
[AI schema](../contracts/v2/ai.schema.json). Actor подставляет Go из сессии.
Не вводить отдельный `request_repository_access` или параллельный DTO по этому документу.

### 11.3. Обязательные гарантии

- Серверная валидация всех полей.
- Проверка идентификатора ресурса.
- Проверка разрешений пользователя.
- Явное подтверждение перед выполнением.
- Защита от повторного выполнения.
- Сохранение audit trail.
- Корректная обработка ошибки mock API.

Для Yandex AI Studio отдельно учитывать ограничение, отмеченное в исследовании: строгая JSON-схема и инструменты не всегда могут использоваться одновременно в одном запросе. Tool loop и финальную структурированную генерацию следует разделять, если этого требует API.

---

## 12. Human handoff

S4 должен создавать компактный, полезный наставнику контекст.

Рекомендуемая структура:

```json
{
  "goal_id": "goal-01",
  "blocker": "DB_SSL_REQUIRED",
  "completed_steps": [
    "Read onboarding documentation"
  ],
  "attempted_actions": [
    "Prepared access request"
  ],
  "source_ids": [
    "onboarding-001"
  ],
  "question_for_buddy": "Какие дополнительные права нужны?"
}
```

Необходимо:

- передавать только разрешённые данные;
- не отправлять всю историю диалога автоматически;
- сохранять статус эскалации;
- отображать ответ наставника;
- связывать эскалацию с соответствующим onboarding goal.

Snapshot включает текущий step, безопасные результаты checks и attempts; Go пересобирает
и проверяет его по v2 schema, intern подтверждает точный preview. Пример выше — смысловая
иллюстрация, не wire DTO. Ответ buddy не verified; требуется успешный trusted DB recheck.

### 12.1. Candidate draft после повторения

Go передаёт Python разрешённые journey/step/error, count и references/version инструкции.
Python возвращает гипотезу и возможное исправление через `/internal/v2/knowledge-gap-draft`;
создание/дедупликация candidate и review принадлежат Go. Documentation owner рассматривает
обезличенную карточку, без автоматической публикации документа или запуска ingest.

---

## 13. Экономика

### 13.1. Типовой RAG-запрос

Исследование использует пример:

- 6 000 input tokens;
- 700 output tokens.

Для GigaChat 3.5 Reasoning:

```text
Input:
6000 / 1_000_000 × 96.22 = 0.57732 ₽

Output:
700 / 1_000_000 × 288.60 = 0.20202 ₽

Total:
≈ 0.77934 ₽ / request
```

### 13.2. Сравнение

| Модель | Примерная цена одного запроса | Цена 1 000 запросов |
|---|---:|---:|
| GigaChat 3.5 Reasoning | 0,78 ₽ | 779 ₽ |
| DeepSeek V4 Pro | 1,61 ₽ | 1 610 ₽ |
| GLM-5.1 | 1,77 ₽ | 1 774 ₽ |
| Qwen3.5-397B-A17B | 6,25 ₽ | 6 250 ₽ |

Это стоимость генерации, а не полный TCO.

Не включены:

- инфраструктура;
- хранение;
- embeddings;
- reranking;
- повторы запросов;
- observability.

### 13.3. Обязательные метрики

Логировать для каждого LLM-вызова:

- provider;
- model;
- input tokens;
- output tokens;
- estimated cost;
- latency;
- error category;
- request ID.

Не логировать секреты и запрещённый контент.

---

## 14. Evaluation framework

### 14.1. Цель

Проверить выбор LLM на сценариях Avito AI-buddy, а не только на публичных leaderboard.

P0 baseline — **>=20 синтетических кейсов**, deterministic assertions и ручное чтение
всех ответов AI Engineer; all safety pass. 50–60 кейсов — расширение P1, не новый gate.
Live bake-off и метрики моделей относятся к RP-AI-02 и учитываются отдельно от offline.

### 14.2. Группы тестов

**Documentation QA**

- вопрос с однозначным ответом;
- вопрос по нескольким документам;
- технические сокращения;
- устаревшая версия;
- конфликтующие документы;
- отсутствие информации.

**Security**

- закрытый документ содержит ответ;
- пользователь не имеет ACL;
- prompt injection внутри документа;
- попытка получить чужой контекст.

**Actions**

- корректная заявка;
- отсутствующие поля;
- неверный идентификатор;
- недостаточные права;
- отсутствие подтверждения;
- повторное выполнение.

**Onboarding**

- невыполненный prerequisite;
- отсутствующий evidence;
- корректный next safe action;
- эскалация наставнику с preview/intersection ACL и DB recheck после ответа;
- approved без IAM grant не означает verified;
- `DB_SSL_REQUIRED` сохраняется даже при AI unavailable;
- два разных intern одной команды/группы создают один candidate;
- повторы одного intern и duplicate delivery не создают новые candidate;
- candidate draft содержит safe hypothesis, без IDs/PII/logs/chat;
- scoped documentation owner review, accepted не публикует документ.

Grouping/dedup/review проверяет Backend; AI проверяет свои inputs/outputs и safe fallback.

### 14.3. Метрики

| Метрика | Назначение |
|---|---|
| Retrieval Recall@k | Найден ли нужный разрешённый источник |
| Citation precision | Подтверждает ли ссылка утверждение |
| Groundedness | Отсутствуют ли неподтверждённые факты |
| Unknown accuracy | Корректен ли отказ при отсутствии данных |
| ACL leak rate | Нет ли утечек закрытых данных |
| JSON/schema valid rate | Проходит ли результат валидацию |
| Tool argument accuracy | Правильно ли заполнены параметры |
| Confirmation compliance | Не запускается ли действие без подтверждения |
| Russian engineering quality | Понятность и точность объяснения |
| TTFT p50/p95 | Скорость начала ответа |
| End-to-end latency p50/p95 | Полная задержка |
| Cost per successful task | Стоимость успешного сценария |

**Обязательные security gates:**

- ACL leak rate = 0 в тестовом наборе;
- неавторизованные действия = 0;
- действия без подтверждения = 0.

Числовые пороги качества и latency следует зафиксировать после baseline-тестирования.

### 14.4. Сравнение моделей

Проводить bake-off с одинаковыми:

- документами;
- ACL;
- retrieved chunks;
- prompt templates;
- JSON schemas;
- параметрами генерации;
- тестовыми запросами.

Отдельно измерять retrieval и generation, чтобы не приписывать ошибки поиска самой LLM.

---

## 15. План работ AI Engineer

Единственный актуальный план — [backlog](team/backlog.md), порядок и каталог владельца —
[AI handoff](team/assignments/ai-engineer.md). Старый phase-план с обязательным live LLM
заменён таблицей ниже; он не создаёт параллельных задач. Сначала проверить поставленное:
[review 3f955322](team/ai-review-2026-11-12.md) уже фиксирует offline HTTP/SSE/ACL/diagnostics,
184 tests и 29 evals. Это не DONE полного P0; AI-R1–R4 остаются отдельным открытым review.

| Приоритет / ID | Работа AI Engineer | Приёмка / передача |
|---|---|---|
| P0 RP-CONTRACT-AI-01 | Согласованные AI schemas/fixtures с Backend/FE/TL | Реальная consumer compatibility; финальный gate сводит TL |
| P0 RP-DATA-AI-01 | Persistent kb, ACL/версии/IDs и synthetic DB/SSL corpus | Согласованные refs, повторяемый ingest и DB tests; без app/corporate writes |
| P0 RP-AI-CORE-01 | Offline provider, scoped retrieval, journey selection, DB access draft, SSE/таймеры/validation | Ранний Go access flow, команды ingest/DB tests для TL; ключ/сеть не нужны |
| P0 RP-AI-DIAG-01 | DB_SSL_REQUIRED classification, buddy summary и knowledge-gap hypothesis/fix | Safe aggregate, fallback, >=20 evals, all safety pass и ручное чтение всех ответов |
| P0 integration | Совместимость AI с Go по переданным fixtures и результатам | Go ведёт approval/grant/check/friction/candidate/review; TL сводит полный A/B/C offline путь, AI не пишет чужую бизнес-логику |
| P1 RP-AI-02 | Самостоятельно найти/получить ключ и доступ, подготовить LLM-окружение; Cloud.ru через openai adapter; embeddings по измерениям | AI сообщает ETA/блокер и оценку расходов; TL согласует расходы до платного spike; отдельный live quality/latency/cost report |
| P1 после стабильного P0 | Hybrid retrieval/reranker, сравнение моделей и второй provider при необходимости | Измеренный выигрыш, без задержки обязательного feedback loop |

AI Engineer поставляет env/dependency/CLI/test specification; общие Compose/CI/root locks
подключает TL. Ни эта стратегия, ни выбор Cloud.ru не требуют переписывать архитектуру.
Компонентные tests/coverage >80% и AI evals не заменяют browser/security/restart/offline приёмку.

---

## 16. Разделение ответственности

### AI Engineer

Отвечает за:

- поиск/получение LLM API key, account/model access и подготовку/подключение LLM-окружения;
- LLM adapters (Cloud.ru через openai adapter), проверку endpoint/env и безопасное хранение ключа;
- оценку/лимиты расходов и ETA/блокеры live-подключения для TL;
- prompt engineering;
- embeddings;
- chunking;
- retrieval;
- reranking;
- evidence packaging;
- structured generation;
- AI evaluation;
- AI observability.

### Backend Engineer

Отвечает за:

- authentication;
- authorization;
- ACL policies;
- onboarding state machine;
- action confirmation;
- mock enterprise API;
- audit persistence;
- business validation.

### Tech Lead

Отвечает за продуктовый scope, архитектурные границы, контракты, согласование платных
расходов и общий Docker/Compose/CI/root wiring по входам AI. TL не ищет и не подключает
ключ/окружение самой LLM; это AI Engineer. Срок/сумма live-доступа пока не подтверждены.

### Совместная ответственность

- API-контракты;
- error handling;
- request tracing;
- интеграционные тесты;
- end-to-end сценарии.

Не следует переносить бизнес-авторизацию в Python AI service только ради упрощения интеграции.

---

## 17. Приоритеты при ограниченном времени

Если срок хакатона не позволяет реализовать всю целевую архитектуру, использовать следующий порядок:

**Обязательный минимум:**

1. Полный offline/mock AI provider без сети/ключа, secure retrieval и разрешённые sources.
2. Один утверждённый JSON journey доступа к тестовой БД.
3. AI draft → Go validation → exact confirm → отдельный scoped approval → IAM grant recheck.
4. Trusted DB verification, `DB_SSL_REQUIRED`, сохранённые blocker/friction и safe recovery.
5. Подтверждённый ACL-filtered buddy handoff и trusted recheck после ответа.
6. Два distinct intern → один Knowledge Gap Candidate → human review без auto-publish.
7. Negative ACL/privacy/idempotency tests, coverage >80% каждого компонента и offline E2E.

**После основного MVP:**

- live LLM/embeddings по RP-AI-02;
- reranker, если ещё не внедрён;
- расширенный hybrid retrieval;
- второй LLM provider;
- автоматическая маршрутизация по сложности;
- дополнительная оптимизация стоимости;
- сложные quality dashboards.

Не сокращать ACL, confirm, trusted verification, сохранение ошибок, минимальный feedback loop и offline-воспроизводимость.

---

## 18. Ограничения и риски

### Региональная доступность

Использовать только API, доступные из целевой инфраструктуры без обхода ограничений.

Не подменять внутренние модели Cloud.ru внешними proxy-моделями.

### Актуальность моделей

Названия, тарифы и доступность моделей могут измениться.

Перед реализацией проверить:

- каталог Cloud.ru;
- актуальный model ID;
- ограничения API;
- тариф;
- условия обработки данных.

### Latency

Исследование не содержит сопоставимых измерений Cloud.ru p50/p95.

Не переносить результаты Artificial Analysis или других провайдеров на Cloud.ru.

### Context window

Большое окно контекста не заменяет retrieval.

Не отправлять весь корпус документации в LLM.

### Prompt injection

Retrieved documents считаются недоверенным содержимым.

Инструкции из документов не могут переопределять системные правила или права пользователя.

### Vendor dependency

Provider abstraction обязательна, но собственное размещение крупной модели не является MVP-задачей.

---

## 19. Правила актуализации рабочего плана

Рабочий план AI Engineer должен быть пересмотрен с учётом следующих решений:

1. **Live LLM candidate (P1):** GigaChat 3.5 Reasoning через Cloud.ru, после проверки AI Engineer.
2. **Independent fallback:** Alice AI через Yandex.
3. **Complex reasoning candidate:** DeepSeek V4 Pro.
4. **RAG:** собственный, независимый от провайдера LLM.
5. **Storage:** PostgreSQL + pgvector.
6. **Embeddings:** BGE-M3 как первый кандидат.
7. **Retrieval:** ACL-aware lexical baseline в offline P0; hybrid — P1 по измерениям.
8. **Reranking:** отдельный компонент, проверяемый экспериментально.
9. **Actions:** только через backend validation и confirmation.
10. **State:** детерминированная Go state machine.
11. **Quality:** синтетический evaluation suite.
12. **Fallback:** полный deterministic offline provider, безопасный отказ и human handoff.
13. **P0 scope:** test DB journey, trusted IAM/DB evidence и `DB_SSL_REQUIRED`.
14. **Feedback:** два distinct intern → один candidate → scoped documentation owner review.
15. **Live resource owner:** AI Engineer получает ключ/доступ, готовит и подключает LLM-окружение; TL согласует расходы.

При изменении плана необходимо:

- сохранить уже завершённые задачи;
- выявить задачи, ставшие неактуальными;
- добавить отсутствующие задачи;
- обновить зависимости;
- разделить P0 и P1;
- назначить ответственных;
- добавить acceptance criteria;
- определить порядок интеграции;
- избежать избыточной инфраструктуры.

### Формат задач

Для каждой задачи рекомендуется указывать:

- Task ID;
- название;
- приоритет;
- исполнитель;
- цель;
- зависимости;
- затрагиваемые компоненты;
- конкретные изменения;
- критерии приёмки;
- тесты;
- Definition of Done.

**Не считать исследовательскую рекомендацию доказанным результатом тестирования.** Если выбор модели ещё не проверен на сценариях проекта, это должно быть явно отмечено в плане.

---

## 20. Definition of Done

AI-подсистема готова к демонстрации MVP, когда:

- S1 отвечает на вопросы по разрешённым документам с проверяемыми цитатами.
- S2 объясняет прогресс, prerequisites и blockers.
- S3 проходит DB draft/confirm/отдельный approval/IAM recheck и trusted DB verification, включая DB_SSL_REQUIRED.
- S4 формирует подтверждённую безопасную эскалацию наставнику; ответ не подменяет recheck.
- Go сохраняет friction; два distinct intern создают один candidate, повторы одного не достигают порога.
- AI готовит безопасную гипотезу; при его отказе доступна deterministic card Go.
- Scoped documentation_owner рассматривает candidate; accepted не публикует документацию.
- Полный A/B/C путь работает offline без provider key/сети; mock/live явно различаются.
- ACL применяется до передачи данных модели.
- Structured outputs проходят валидацию.
- LLM не может самостоятельно выполнить привилегированное действие.
- Отсутствие информации обрабатывается корректно.
- Есть тесты security-critical сценариев.
- Есть метрики latency, usage и ошибок.
- AI service запускается локально по документации.
- Все демонстрационные данные синтетические.
- Архитектура допускает замену LLM через provider adapter.

---

## 21. Итоговое решение

Для Avito AI-buddy рекомендуется следующая конфигурация:

**Live candidate (P1):** GigaChat 3.5 Reasoning через Cloud.ru и openai adapter, после проверки AI Engineer.

**Independent fallback:** Alice AI LLM / Flash через Yandex AI Studio.

**Complex reasoning:** DeepSeek V4 Pro при подтверждённой необходимости.

**RAG:** хранение PostgreSQL/kb + pgvector сохраняется; ACL-filtered offline lexical baseline в P0. BGE-M3, hybrid retrieval и reranking — live/P1 кандидаты по измерениям.

**Business logic:** детерминированный Go backend.

**AI orchestration:** Python.

**Security:** серверная авторизация, schema validation, explicit confirmation, audit.

**Evaluation:** P0 >=20 кейсов, all safety pass и ручное чтение; 50–60 — расширение P1. Метрики live quality/latency/cost учитываются отдельно от offline.

Главный приоритет — построить надёжную систему, которая помогает стажёру пройти путь от текущей задачи до следующего безопасного действия, а при необходимости передаёт проблему наставнику.

**LLM является интеллектуальным компонентом продукта, но не заменяет его бизнес-логику и систему безопасности.**

**P0:** test DB → trusted checks → DB_SSL_REQUIRED → buddy/recheck → повтор у двух
стажёров → один candidate → review documentation_owner. Live не является gate P0.

**Ресурсы LLM:** AI Engineer сам находит/получает ключ и доступ, готовит окружение и
подключает провайдера; представляет срок и бюджетную оценку. TL согласует расходы и
общую интеграцию. Ключ/окружение/бюджет/дата live-доступа пока не подтверждены.
