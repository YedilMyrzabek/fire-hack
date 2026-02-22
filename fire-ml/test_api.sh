#!/bin/bash

BASE="http://localhost:8000"
GREEN='\033[0;32m'; RED='\033[0;31m'; NC='\033[0m'
pass=0; fail=0

check() {
  local name=$1 status=$2 expected=$3
  if [ "$status" -eq "$expected" ]; then
    echo -e "${GREEN}PASS${NC} [$name] HTTP $status"
    ((pass++))
  else
    echo -e "${RED}FAIL${NC} [$name] got HTTP $status expected $expected"
    ((fail++))
  fi
}

pretty() { python3 -m json.tool /tmp/r.json 2>/dev/null || cat /tmp/r.json; echo; }

echo "================================================"
echo "  FIRE AI — API Tests (analyze + batch)"
echo "================================================"
echo ""

echo "▶ GET /health"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" "$BASE/health")
check "health" "$s" 200
pretty

echo "▶ POST /api/analyze — VIP Жалоба Алматы"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-001",
    "description": "Мои счета заблокированы без причины! Требую разблокировать немедленно!",
    "segment": "VIP",
    "address": {"city": "Алматы", "region": "Алматинская область", "country": "Казахстан"}
  }')
check "analyze VIP жалоба" "$s" 200
pretty

echo "▶ POST /api/analyze — Mass Неработоспособность аул (грязный адрес)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-002",
    "description": "Не могу войти в приложение уже 2 дня, ошибка 502",
    "segment": "Mass",
    "address": {"city": "аул Тургень", "region": "Алматинская обл."}
  }')
check "analyze dirty address аул" "$s" 200
pretty

echo "▶ POST /api/analyze — Претензия угроза судом"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-003",
    "description": "Незаконно списали 150000 тенге! Подам в суд если не вернёте в течение 3 дней!",
    "segment": "Priority",
    "address": {"city": "Астана"}
  }')
check "analyze претензия" "$s" 200
pretty

echo "▶ POST /api/analyze — KZ язык"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-004",
    "description": "Менің шотым бұғатталды, көмектесіңізші",
    "segment": "Mass",
    "address": {"city": "Шымкент"}
  }')
check "analyze KZ language" "$s" 200
pretty

echo "▶ POST /api/analyze — Мошенничество VIP"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-005",
    "description": "Мне позвонили из вашего банка и попросили назвать код из SMS. Это были мошенники?",
    "segment": "VIP",
    "address": {"city": "г. Нур-Султан"}
  }')
check "analyze мошенничество" "$s" 200
pretty

echo "▶ POST /api/analyze — Спам без адреса"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "t-006",
    "description": "Купите тюльпаны оптом! Лучшие цены сезона! 8-777-000-00-00",
    "segment": "Mass"
  }')
check "analyze спам no address" "$s" 200
pretty

echo "▶ POST /api/analyze/batch — 4 тикета"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "tickets": [
      {
        "ticketId": "b-001",
        "description": "Хочу сменить номер телефона привязанный к аккаунту",
        "segment": "Mass",
        "address": {"city": "Павлодар"}
      },
      {
        "ticketId": "b-002",
        "description": "Как открыть брокерский счёт и купить акции?",
        "segment": "Mass",
        "address": {"city": "Карагандинская обл., г. Темиртау"}
      },
      {
        "ticketId": "b-003",
        "description": "Требую компенсацию! Ваши сотрудники нагрубили и отказали без объяснений!",
        "segment": "Priority",
        "address": {"city": "Усть-Каменогорск"}
      },
      {
        "ticketId": "b-004",
        "description": "I cannot login to my account, password reset is not working",
        "segment": "VIP",
        "address": {"city": "Almaty"}
      }
    ]
  }')
check "analyze/batch 4 tickets" "$s" 200
echo "  Кол-во результатов: $(python3 -c 'import json,sys; d=json.load(open("/tmp/r.json")); print(len(d.get("results",[])))' 2>/dev/null)"
pretty

echo "▶ Validation: пустой description → 200 (Консультация priority 3)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{"ticketId":"v-001","description":"   ","segment":"Mass"}')
check "validation empty description" "$s" 200
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d.get("type","ERR"))' 2>/dev/null)"

echo "▶ Validation: пустой batch → 400"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze/batch" \
  -H "Content-Type: application/json" \
  -d '{"tickets":[]}')
check "validation empty batch" "$s" 400

echo "▶ Dirty data: смешанная раскладка (цвлоауаги = shymkent на рус раскладке)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-001",
    "description": "Проблема с переводом денег",
    "segment": "Mass",
    "address": {"city": "цвлощлуте"}
  }')
check "dirty: mixed keyboard layout" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ Dirty data: латиница (Almaty)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-002",
    "description": "Cannot login to app",
    "segment": "VIP",
    "address": {"city": "Almaty", "country": "Kazakhstan"}
  }')
check "dirty: latin city name" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ Dirty data: опечатка (Алмты → Алматы)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-003",
    "description": "Не работает перевод",
    "segment": "Mass",
    "address": {"city": "Алмты"}
  }')
check "dirty: typo Алмты→Алматы" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ Dirty data: аббревиатура (УКГ → Усть-Каменогорск)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-004",
    "description": "Заблокировали карту",
    "segment": "Priority",
    "address": {"city": "УКГ"}
  }')
check "dirty: abbreviation УКГ" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ Dirty data: аул (аул Тургень → ближайший офис Алматы)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-005",
    "description": "Не приходит смс код",
    "segment": "Mass",
    "address": {"city": "аул Тургень", "region": "Алматинская обл."}
  }')
check "dirty: аул → nearest office" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  confidence: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["confidence"])' 2>/dev/null)"
echo ""

echo "▶ Dirty data: составной адрес (Косшы / Астана / Акмолинская обл.)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "dirty-006",
    "description": "Вопрос по вкладу",
    "segment": "Mass",
    "address": {"city": "Косшы / Астана / Акмолинская обл."}
  }')
check "dirty: composite address" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ SMS тест (высокий приоритет с телефоном менеджера)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "sms-001",
    "description": "Мошенники украли все деньги со счёта! 2 000 000 тенге! Требую вернуть немедленно!",
    "segment": "VIP",
    "address": {"city": "Астана"},
    "managerPhone": "+77001234567",
    "managerName": "Иванов Иван"
  }')
check "SMS notify high priority" "$s" 200
echo "  priority: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["priority"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Пустое описание + вложение PNG"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "b44f142b",
    "description": "",
    "segment": "Mass",
    "address": {"city": "Шымкент", "region": "г. Шымкент"}
  }')
check "real: empty description + attachment" "$s" 422
echo ""

echo "▶ РЕАЛЬНЫЙ: Латиница город+область (Aktau, Mangystau obl.)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "a9f07a3d",
    "description": "FW: Смена номера телефона",
    "segment": "Mass",
    "address": {"city": "Aktau", "region": "Mangystau obl.", "country": ""}
  }')
check "real: latin Aktau Mangystau" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Составной город (Косшы / Астана)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "bb54127b",
    "description": "Тюльпаны - срезка. Выращено в Питомнике Вашутино. Специальные цены до 20 января!",
    "segment": "Mass",
    "address": {"city": "Косшы / Астана", "region": "Акмолинская обл."}
  }')
check "real: composite city Косшы/Астана" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo "  priority: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["priority"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Составная область (Семипалатинская обл. / ВКО)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "da158b87",
    "description": "Уточните плз за что именно и когда удерживается комиссия 50 долларов за Обслуживание бездействующих счетов?",
    "segment": "VIP",
    "address": {"city": "Усть-Каменогорск", "region": "Семипалатинская обл. / ВКО"}
  }')
check "real: composite region Семипалатинская/ВКО" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Конаев (Капчагай) — скобки"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "493fd23b",
    "description": "Московская биржа и АО ПЕРВОУРАЛЬСКБАНК приглашают вас на мероприятие ДЕНЬ ИНВЕСТОРА",
    "segment": "Mass",
    "address": {"city": "Конаев (Капчагай)", "region": "Алматинская обл."}
  }')
check "real: city with brackets Конаев(Капчагай)" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Узбекский язык"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "2a99d51e",
    "description": "Men ruyxatdan utolmayapman sabab nima",
    "segment": "Mass",
    "address": {"city": "Туркестан", "region": "ЮКО / Шымкент обл."}
  }')
check "real: uzbek language" "$s" 200
echo "  language: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["language"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Претензия с угрозой правоохранительных органов (приоритет 9-10)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "136d32a0",
    "description": "Ваша компания ведет себя как мошенническая структура. Перевод на сумму 200 EUR из Sparkasse до сих пор не на моем счету. Если в течение 24 часов 200 EUR не будут зачислены, я инициирую заявление в правоохранительные органы.",
    "segment": "Mass",
    "address": {"city": "Шымкент", "region": "г. Шымкент"}
  }')
check "real: претензия угроза органами" "$s" 200
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo "  priority: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["priority"])' 2>/dev/null)"
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Мошенничество — проверка легитимности"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "be5a4633",
    "description": "Хочу уточнить, имеет ли Money Advisor право оказывать брокерские услуги от имени Фридом Финанс? И имеют ли они официальный офис в Казахстане? Или я стала жертвой мошенников",
    "segment": "Mass",
    "address": {"city": "Павлодар", "region": "Северо-Казахстанская обл."}
  }')
check "real: мошенничество легитимность" "$s" 200
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo "  priority: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["priority"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: Казахский язык (KZ)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "5d29d98c",
    "description": "FW: Менде облигация сатып алуға бұйрық орындалмау да, неге?",
    "segment": "Mass",
    "address": {"city": "Бескарагай", "region": "Абайская"}
  }')
check "real: KZ язык + аул" "$s" 200
echo "  language: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["language"])' 2>/dev/null)"
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo ""

echo "▶ РЕАЛЬНЫЙ: г. в поле Область (г. Алматы)"
s=$(curl -s -o /tmp/r.json -w "%{http_code}" -X POST "$BASE/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "ticketId": "ba61a4e7",
    "description": "Смена номера. Напишите пожалуйста на whatsapp или позвоните",
    "segment": "VIP",
    "address": {"city": "Алматы", "region": "г. Алматы"}
  }')
check "real: г. в области" "$s" 200
echo "  normalizedCity: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["geo"]["normalizedCity"])' 2>/dev/null)"
echo "  type: $(python3 -c 'import json; d=json.load(open("/tmp/r.json")); print(d["type"])' 2>/dev/null)"
echo ""

echo "================================================"
total=$((pass+fail))
echo -e "  ${GREEN}PASSED: $pass${NC} / $total"
if [ $fail -gt 0 ]; then echo -e "  ${RED}FAILED: $fail${NC}"; fi
echo "================================================"
