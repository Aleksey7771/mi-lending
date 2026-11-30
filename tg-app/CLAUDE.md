# tg-app — Telegram Mini App «ДВ Морепродукты»

Клиентский каталог товаров для Telegram Mini App. Работает как точка входа из бота
или по прямой ссылке t.me/ИМЯ_БОТА/app. Не требует бэкенда — всё статично.

---

## Файловая структура

```
tg-app/
├── index.html          # Точка входа. Скелет всех 4 экранов + нижняя навигация.
├── css/
│   └── app.css         # Все стили. Telegram-нативный вид, тёмная тема, мобильный layout.
├── js/
│   ├── data.js         # ⭐ ДАННЫЕ. Единственный файл, где меняем каталог и контакты.
│   └── app.js          # Вся логика: инициализация SDK, навигация, рендер экранов.
└── CLAUDE.md           # Этот файл
```

---

## Экраны и навигация

| ID экрана        | Нижняя вкладка | Что показывает             |
|------------------|---------------|---------------------------|
| `screen-catalog` | 🛒 Каталог    | Список товаров с фильтром по категориям |
| `screen-price`   | 📋 Прайс      | Полный прайс-лист по категориям |
| `screen-contacts`| 📞 Контакты   | Контакты, доставка, сертификаты |
| `screen-product` | —             | Детали товара (slide-in поверх каталога) |

**Как работает переход:**
- Нижняя навигация → `showScreen(id, false)` — прямой переход, очищает стек
- Карточка товара → `showScreen("product", true)` — пушим в стек (анимация вправо)
- «Назад» / Telegram BackButton → `goBack()` — возвращаемся в стек

---

## Где менять данные

### Контакты компании
Файл: [js/data.js](js/data.js), объект `COMPANY` (строки 7–21)

```js
const COMPANY = {
  name: "ДВ Морепродукты",           // название компании
  managerUsername: "manager_alexey",  // ← ИЗМЕНИТЬ: Telegram username без @
  phone: "+7 (924) 000-00-00",       // ← ИЗМЕНИТЬ
  inn: "000000000000",               // ← ИЗМЕНИТЬ
  ...
};
```

### Добавить / убрать товар
Файл: [js/data.js](js/data.js), массив `CATALOG`

Скопируй любой объект и измени поля. Поле `in_stock: false` — товар показывается
с плашкой «Нет в наличии» и кнопкой «Уведомить о поступлении».

### Обновить цену
Файл: [js/data.js](js/data.js), найди товар по `id`, измени `price_retail` или `price_wholesale`.
Дату обновления прайса: `COMPANY.priceUpdated`.

---

## Как подключить к боту (деплой)

1. Залить `tg-app/` на любой статичный хостинг (GitHub Pages, Vercel, Nginx на VPS)
2. В BotFather: `/newapp` → указать URL хостинга
3. В боте добавить кнопку (InlineKeyboardButton с `web_app={"url": "https://..."}`)

Пример кнопки в aiogram 3:
```python
from aiogram.types import WebAppInfo, InlineKeyboardButton

btn = InlineKeyboardButton(
    text="🛒 Открыть каталог",
    web_app=WebAppInfo(url="https://ВАШ_ДОМЕН/tg-app/")
)
```

---

## Telegram WebApp SDK

SDK подключается в `index.html` первым скриптом. В `app.js:initTelegram()`:
- `tg.ready()` — сообщает Telegram что приложение загружено
- `tg.expand()` — разворачивает на всю высоту
- `tg.colorScheme` — светлая/тёмная тема → класс `dark` на `<body>`
- `tg.BackButton` — нативная кнопка «Назад» в шапке Telegram
- `tg.openTelegramLink(url)` — открывает ссылку внутри Telegram (не браузер)

При запуске вне Telegram (браузер) SDK недоступен — `tg` будет `undefined`,
приложение работает в fallback-режиме (ссылки открываются в `_blank`).

---

## Добавление новой категории

1. `data.js` → добавь товары с новым значением `category`
2. `app.js:getCategoryLabel()` → добавь маппинг `{ новая_категория: "Эмодзи Название" }`
3. `app.js:categoryToSlug()` → добавь slug для CSS-класса героя
4. `app.css` → добавь `.product-hero.hero-SLUG { background: gradient; }`

---

## Комментарии по коду

- **Русский язык** в интерфейсе; комментарии в файлах — русские
- Нет фреймворков, нет build-step — открываем `index.html` напрямую
- Переходы между экранами: CSS `transform + opacity`, 230 мс
- Шрифт: системный (`-apple-system, BlinkMacSystemFont, ...`) — мгновенная загрузка
- Горизонтальной прокрутки нет: `overflow-x: hidden` на `body`, `max-width: 430px`
