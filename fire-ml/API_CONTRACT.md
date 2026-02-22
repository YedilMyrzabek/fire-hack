# FIRE AI Service — API Contract

Base URL (внутри Docker сети): `http://fire-ai-service:8000`
Base URL (локально для тестов): `http://localhost:8000`

---

## GET /health

Проверка статуса сервиса.

**Response 200:**
```json
{
  "status": "ok",
  "model": "gpt-4o",
  "version": "1.0.0",
  "uptime_seconds": 142,
  "openai_reachable": true
}
```

---

## POST /api/analyze

Анализ одного тикета (с поддержкой фото/вложений).

### Request Body

```json
{
  "ticketId": "uuid-или-любой-строковый-id",
  "description": "Текст обращения клиента (макс 5000 символов)",
  "segment": "Mass",
  "address": {
    "country": "Казахстан",
    "region": "Алматинская область",
    "city": "Алматы",
    "street": "пр. Абая",
    "building": "150"
  },
  "attachments": [
    {
      "type": "image",
      "base64": "iVBORw0KGgoAAAANS...",
      "url": null,
      "mimeType": "image/jpeg"
    }
  ],
  "managerPhone": "+77001234567",
  "managerName": "Иванов Иван"
}
```

### Поля Request

| Поле | Тип | Обязательный | Описание |
|------|-----|:---:|---------|
| `ticketId` | string | ✅ | ID тикета из БД бэкенда |
| `description` | string | ✅ | Текст обращения. Пустой — ошибка 422 |
| `segment` | `Mass\|VIP\|Priority` | ❌ | По умолчанию `Mass` |
| `address` | object | ❌ | Адрес клиента для геокодинга |
| `address.country` | string\|null | ❌ | Страна. Если не КЗ — автоматически `isAbroad=true` |
| `address.region` | string\|null | ❌ | Область |
| `address.city` | string\|null | ❌ | Город |
| `address.street` | string\|null | ❌ | Улица |
| `address.building` | string\|null | ❌ | Дом |
| `attachments` | array | ❌ | Вложения (макс 5 штук) |
| `managerPhone` | string\|null | ❌ | Телефон менеджера для SMS при priority >= 7 |
| `managerName` | string\|null | ❌ | Имя менеджера для SMS |

---

### Формат вложений (attachments) — фотографии и документы

Каждый элемент массива `attachments`:

```json
{
  "type": "image",
  "base64": "строка base64 без префикса data:...",
  "url": null,
  "mimeType": "image/jpeg"
}
```

**Правила:**
- Нужен либо `base64` либо `url` — не оба и не пустые
- `base64` — чистая строка без `data:image/jpeg;base64,` префикса
- Максимальный размер файла: **15 MB** на вложение
- Максимум **5 вложений** на тикет

**Поддерживаемые mimeType:**

| mimeType | Описание | Обработка |
|----------|----------|-----------|
| `image/jpeg` | JPEG фото | GPT-4o Vision + Tesseract OCR |
| `image/png` | PNG скриншот | GPT-4o Vision + Tesseract OCR |
| `image/webp` | WebP | GPT-4o Vision + Tesseract OCR |
| `image/gif` | GIF | GPT-4o Vision |
| `application/pdf` | PDF документ | pdf2image → постраничный Tesseract OCR |

**Пример — фото через base64:**
```json
{
  "attachments": [
    {
      "type": "image",
      "base64": "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8U...",
      "url": null,
      "mimeType": "image/jpeg"
    }
  ]
}
```

**Пример — фото через URL:**
```json
{
  "attachments": [
    {
      "type": "image",
      "base64": null,
      "url": "https://storage.example.com/tickets/screenshot_123.png",
      "mimeType": "image/png"
    }
  ]
}
```

**Пример — PDF документ через base64:**
```json
{
  "attachments": [
    {
      "type": "image",
      "base64": "JVBERi0xLjQKJeLjz9MKMSAwIG9iago8PAovVHlwZSAvQ2F0YWxvZw...",
      "url": null,
      "mimeType": "application/pdf"
    }
  ]
}
```

**Пример — несколько вложений:**
```json
{
  "attachments": [
    {
      "type": "image",
      "base64": "iVBORw0KGgo...",
      "url": null,
      "mimeType": "image/png"
    },
    {
      "type": "image",
      "base64": null,
      "url": "https://storage.example.com/doc.pdf",
      "mimeType": "application/pdf"
    }
  ]
}
```

---

### Response 200

```json
{
  "ticketId": "uuid-или-любой-строковый-id",
  "type": "Жалоба",
  "sentiment": "negative",
  "priority": 8,
  "language": "RU",
  "summary": "Клиент сообщает о блокировке счёта. Рекомендуется срочно проверить статус счёта и связаться с клиентом.",

  "geo": {
    "lat": 43.222,
    "lon": 76.851,
    "normalizedCity": "алматы",
    "confidence": "high",
    "nearestOffice": "алматы",
    "isAbroad": false
  },

  "requiredSkills": ["VIP"],
  "requiredManagerTier": "Ведущий спец",

  "confidence": 0.95,
  "escalationRisk": "high",
  "entities": {
    "amount": "125$",
    "deadline": "в течение 24 часов",
    "product": "брокерский счёт",
    "transactionId": null
  },

  "isDuplicate": false,
  "duplicateOf": null,
  "anomalyFlags": []
}
```

### Поля Response

| Поле | Тип | Описание |
|------|-----|---------|
| `ticketId` | string | Эхо входного ID |
| `type` | string | Классифицированный тип (7 вариантов) |
| `sentiment` | `positive\|neutral\|negative` | Тональность обращения |
| `priority` | integer 1–10 | Срочность обработки |
| `language` | `RU\|KZ\|ENG` | Язык обращения |
| `summary` | string | Суть + рекомендация менеджеру (макс 500 символов) |
| **geo** | object | Результат геокодинга |
| `geo.lat` | float\|null | Широта клиента |
| `geo.lon` | float\|null | Долгота клиента |
| `geo.normalizedCity` | string\|null | Нормализованное название города |
| `geo.confidence` | `high\|medium\|low\|unknown` | Уверенность геокодинга |
| `geo.nearestOffice` | string\|null | **Ближайший офис Freedom Finance** (использовать для маршрутизации) |
| `geo.isAbroad` | boolean | `true` → клиент из-за рубежа → применить правило 50/50 Астана/Алматы |
| **requiredSkills** | string[] | Навыки менеджера для этого тикета: `["VIP"]`, `["KZ"]`, `["ENG"]`, `["VIP","KZ"]` или `[]` |
| **requiredManagerTier** | string\|null | Минимальная должность: `"Глав спец"` (Смена данных), `"Ведущий спец"` (priority≥8) или `null` |
| **confidence** | float 0.0–1.0 | Уверенность классификации типа |
| **escalationRisk** | `low\|medium\|high` | Риск перехода в Претензию |
| **entities.amount** | string\|null | Сумма денег из текста |
| **entities.deadline** | string\|null | Дедлайн/срочность из текста |
| **entities.product** | string\|null | Продукт/сервис FF |
| **entities.transactionId** | string\|null | ID транзакции/заявки |
| **isDuplicate** | boolean | `true` если похожий тикет уже существует (cosine ≥ 0.92) |
| **duplicateOf** | string\|null | ticketId оригинала (если `isDuplicate=true`) |
| `anomalyFlags` | string[] | Всегда `[]` для одиночных тикетов |

---

### Типы обращений (type)

| Значение | Описание |
|----------|---------|
| `Жалоба` | Эмоциональное недовольство без официальных требований |
| `Смена данных` | Изменение личных данных → обязателен `Глав спец` |
| `Консультация` | Вопрос по продукту/услуге |
| `Претензия` | Официальное требование с угрозой суда/органов |
| `Неработоспособность приложения` | Технические проблемы |
| `Мошеннические действия` | Подозрение на мошенничество |
| `Спам` | Нерелевантная рассылка |

---

### Правила маршрутизации (requiredSkills + requiredManagerTier)

Бэкенд использует эти поля напрямую для фильтрации менеджеров:

```
1. geo.isAbroad = true  OR  geo.confidence = "unknown"
   → 50/50 Астана / Алматы (Round Robin)

2. geo.isAbroad = false
   → офис = geo.nearestOffice

3. Фильтр менеджеров:
   - position >= requiredManagerTier (если задан)
   - skills содержит ВСЕ элементы requiredSkills

4. Из отфильтрованных — 2 с наименьшей нагрузкой → Round Robin
```

---

## POST /api/analyze/batch

Анализ пакета тикетов (макс 50, обрабатываются параллельно).
Тикеты **автоматически сортируются** по приоритету сегмента (VIP → Priority → Mass) перед обработкой.

### Request Body

```json
{
  "tickets": [
    {
      "ticketId": "ticket-001",
      "description": "Не могу войти в приложение",
      "segment": "VIP",
      "address": { "city": "Алматы" },
      "attachments": [
        {
          "type": "image",
          "base64": "iVBORw0KGgo...",
          "url": null,
          "mimeType": "image/png"
        }
      ]
    },
    {
      "ticketId": "ticket-002",
      "description": "Прошу помочь с открытием счёта",
      "segment": "Mass",
      "address": { "city": "Астана" }
    }
  ]
}
```

### Response 200

```json
{
  "results": [
    {
      "ticketId": "ticket-001",
      "type": "Неработоспособность приложения",
      "sentiment": "negative",
      "priority": 7,
      "language": "RU",
      "summary": "Клиент не может авторизоваться в приложении.",
      "geo": {
        "lat": 43.222,
        "lon": 76.851,
        "normalizedCity": "алматы",
        "confidence": "high",
        "nearestOffice": "алматы",
        "isAbroad": false
      },
      "requiredSkills": ["VIP"],
      "requiredManagerTier": "Ведущий спец",
      "confidence": 0.97,
      "escalationRisk": "medium",
      "entities": {
        "amount": null,
        "deadline": null,
        "product": "мобильное приложение",
        "transactionId": null
      },
      "isDuplicate": false,
      "duplicateOf": null,
      "anomalyFlags": []
    }
  ],
  "anomalies": [
    {
      "flag": "POSSIBLE_OUTAGE",
      "city": "алматы",
      "count": 5,
      "message": "Возможный сбой сервиса: 5 обращений о неработоспособности приложения из алматы",
      "severity": "high"
    }
  ]
}
```

### Поля anomalies (batch-level)

| flag | severity | Триггер |
|------|----------|---------|
| `POSSIBLE_OUTAGE` | high/medium | 3+ тикетов "Неработоспособность" из одного города |
| `FRAUD_WAVE` | critical | 3+ тикетов "Мошеннические действия" в одном батче |
| `ESCALATION_STORM` | high | 3+ тикетов "Претензия" в одном батче |
| `HIGH_PRIORITY_SPIKE` | medium | 5+ тикетов с priority ≥ 8 |
| `SPAM_FLOOD` | low | 10+ спам-тикетов |

---

## POST /api/route

Полный каскад маршрутизации по ТЗ §3.2.
Принимает результат `/api/analyze` + список менеджеров → возвращает назначенного менеджера.

### Request Body

```json
{
  "ticket": {
    "ticketId": "ticket-001",
    "type": "Жалоба",
    "sentiment": "negative",
    "priority": 8,
    "language": "KZ",
    "summary": "...",
    "geo": {
      "lat": 43.222,
      "lon": 76.851,
      "normalizedCity": "алматы",
      "confidence": "high",
      "nearestOffice": "алматы",
      "isAbroad": false
    },
    "requiredSkills": ["VIP", "KZ"],
    "requiredManagerTier": "Ведущий спец",
    "confidence": 0.95,
    "escalationRisk": "high",
    "entities": { "amount": null, "deadline": null, "product": null, "transactionId": null },
    "isDuplicate": false,
    "duplicateOf": null,
    "anomalyFlags": []
  },
  "managers": [
    {
      "id": "mgr-001",
      "name": "Петров Алексей",
      "position": "Ведущий спец",
      "skills": ["VIP", "KZ"],
      "businessUnit": "алматы",
      "currentLoad": 3
    },
    {
      "id": "mgr-002",
      "name": "Сидорова Анна",
      "position": "Спец",
      "skills": ["KZ"],
      "businessUnit": "алматы",
      "currentLoad": 1
    }
  ],
  "businessUnits": [
    { "id": "bu-001", "name": "алматы", "lat": 43.222, "lon": 76.851 }
  ],
  "rrCounter": 5
}
```

### Поля Request

| Поле | Тип | Описание |
|------|-----|---------|
| `ticket` | AnalyzeResponse | Полный объект из `/api/analyze` |
| `managers` | array | Список менеджеров из БД (макс 500) |
| `managers[].id` | string | ID менеджера |
| `managers[].name` | string | ФИО |
| `managers[].position` | string | `Спец` \| `Ведущий спец` \| `Глав спец` |
| `managers[].skills` | string[] | `["VIP", "KZ", "ENG"]` |
| `managers[].businessUnit` | string | Название офиса (в нижнем регистре) |
| `managers[].currentLoad` | integer | Текущее кол-во тикетов в работе |
| `businessUnits` | array | Список офисов (опционально, для доп. гео-расчётов) |
| `rrCounter` | integer | Глобальный счётчик Round Robin — хранит и передаёт бэкенд |

### Response 200

```json
{
  "assignedManager": {
    "id": "mgr-001",
    "name": "Петров Алексей",
    "position": "Ведущий спец",
    "skills": ["VIP", "KZ"],
    "businessUnit": "алматы",
    "currentLoad": 3
  },
  "alternateManager": {
    "id": "mgr-003",
    "name": "Нурланов Берик",
    "position": "Ведущий спец",
    "skills": ["VIP", "KZ"],
    "businessUnit": "алматы",
    "currentLoad": 5
  },
  "targetOffice": "алматы",
  "reason": "Офис: алматы | Навыки: VIP, KZ | Должность: Ведущий спец | Нагрузка: 3",
  "appliedFilters": [
    "geo:nearest→алматы",
    "skills:['VIP', 'KZ']+tier:Ведущий спец"
  ],
  "fallbackUsed": false
}
```

### Поля Response

| Поле | Тип | Описание |
|------|-----|---------|
| `assignedManager` | object\|null | Назначенный менеджер (null если никого нет) |
| `alternateManager` | object\|null | Второй кандидат для следующего Round Robin |
| `targetOffice` | string | Офис куда направлен тикет |
| `reason` | string | Человекочитаемое объяснение назначения |
| `appliedFilters` | string[] | Список применённых фильтров (для дебага) |
| `fallbackUsed` | boolean | `true` если пришлось снизить требования к навыкам |

---

## POST /api/assistant  (Star Task)

AI-ассистент дашборда. Принимает вопрос на русском + агрегированные данные,
возвращает текстовый ответ и конфиг графика для Chart.js / Recharts.

### Request Body

```json
{
  "query": "Покажи распределение типов обращений по городам",
  "context": {
    "totalTickets": 31,
    "byType": { "Жалоба": 5, "Спам": 3, "Консультация": 12 },
    "byOffice": { "алматы": 8, "астана": 6 },
    "avgPriority": 6.4,
    "dateRange": "2024-01-01 — 2024-01-31"
  }
}
```

### Response 200

```json
{
  "answer": "За январь 2024 большинство обращений составляют консультации (39%). Алматы лидирует по объёму.",
  "chart": {
    "chartType": "bar",
    "title": "Типы обращений по городам",
    "labels": ["алматы", "астана"],
    "datasets": [
      {
        "label": "Жалоба",
        "data": [3, 2],
        "backgroundColor": ["rgba(255,99,132,0.5)", "rgba(255,99,132,0.5)"],
        "borderColor": "#FF6384"
      }
    ],
    "xLabel": "Город",
    "yLabel": "Кол-во тикетов"
  },
  "sql": "SELECT city, type, COUNT(*) FROM ticket_analysis GROUP BY city, type"
}
```

---

## Коды ошибок

| Код | Причина |
|-----|---------|
| 400 | Пустой массив тикетов |
| 422 | Невалидные данные (пустой description, нет base64/url у attachment, >50 тикетов) |
| 429 | Rate limit: `/api/analyze` — 30 req/min, `/api/analyze/batch` — 5 req/min |
| 500 | Внутренняя ошибка. Тело: `{"error": "internal_server_error", "request_id": "abc12345"}` |

Каждый ответ содержит заголовок `X-Request-ID` для трассировки в логах.

---

## Пример полного флоу (бэкенд)

```
1. Получить CSV тикеты из БД

2. POST /api/analyze/batch
   body: { tickets: [...] }
   → получить results[] + anomalies[]

3. Для каждого тикета из results:
   POST /api/route
   body: {
     ticket: <AnalyzeResponse>,
     managers: <список из БД>,
     rrCounter: <глобальный счётчик>
   }
   → получить assignedManager
   → сохранить назначение в БД
   → увеличить rrCounter на 1

4. Если anomalies[] не пустой → создать инцидент / уведомить супервайзера

5. Отобразить результаты в UI
```
