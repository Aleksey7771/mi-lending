/**
 * data.js — единственный источник правды для всех бизнес-данных.
 * Здесь меняем: контакты компании, каталог товаров, условия доставки.
 * Цены, наличие, происхождение — только отсюда, никогда не вписываем вручную в HTML.
 */

// ─── КОМПАНИЯ ───────────────────────────────────────────────────────────────
const COMPANY = {
  name: "Торговый Рыбный Дом",
  legalForm: "ООО",
  fullName: "ООО «ТОРГОВЫЙ РЫБНЫЙ ДОМ»",
  managerUsername: "optovikvld",            // Telegram username без @
  phone: "+7 (914) 326-50-50",
  phone2: "+7 (914) 706-66-36",
  email: "fish-house@inbox.ru",
  inn: "2536348259",
  kpp: "253601001",
  ogrn: "1242500031454",
  address: "Владивосток, ул. Толстого 25, кв. 231",
  bank: "ООО «Точка Банк»",
  bik: "44525104",
  rs: "40702810120000237066",
  ks: "30101810745374525104",
  responseTime: "2 часа",
  deliveryVlad: "500 ₽",
  deliveryFreeFrom: 20000,
  priceUpdated: "30 ноября 2026",
  certNote: "Вся продукция имеет ветеринарные сертификаты (ФГИС «Меркурий»)",
  geography: "Поставки с Камчатки, Сахалина и Приморья",
  about: "Оптовые поставки красной икры, рыбы и морепродуктов с Дальнего Востока. Работаем с ресторанами, магазинами и розничными покупателями.",
};

// ─── КАТАЛОГ ТОВАРОВ ─────────────────────────────────────────────────────────
// Источник цен: «Прайс ТРД клиент 23.11.2026.xlsx» — самовывоз со склада Владивосток.
// price_wholesale — цена из прайса.
// price_retail    — price_wholesale × 1.15 (мелкий заказ / доставка).
//                   Скорректируй при необходимости.
// Категории: "икра" | "красная рыба" | "белая рыба" | "морепродукты"
const CATALOG = [

  // ─── ИКРА ───────────────────────────────────────────────────────────────
  {
    id: "ikra-gorbushi",
    name: "Икра горбуши",
    category: "икра",
    form: "солёная, зернистая",
    unit: "кг",
    emoji: "🔴",
    origin: "Камчатка",
    price_retail: 15000,
    price_wholesale: 13000,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Нежный вкус, средняя зернистость. Производитель: РК им. Ленина. " +
      "Сезон: август–октябрь. Упаковка: блок 12 кг. Сертификат ФГИС «Меркурий».",
  },
  {
    id: "ikra-kety",
    name: "Икра кеты",
    category: "икра",
    form: "солёная, зернистая",
    unit: "кг",
    emoji: "🔴",
    origin: "Камчатка",
    price_retail: 15000,
    price_wholesale: 13000,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Крупное зерно, насыщенный вкус. Производитель: РК им. Ленина (Колхоз Ленина). " +
      "Большое наличие — 26 блоков. Упаковка: блок 12 кг.",
  },
  {
    id: "ikra-kijucha",
    name: "Икра кижуча",
    category: "икра",
    form: "солёная, зернистая",
    unit: "кг",
    emoji: "🔴",
    origin: "Камчатка",
    price_retail: 15000,
    price_wholesale: 13000,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Редкий деликатес. Яркий цвет, интенсивный вкус. РК им. Ленина. " +
      "Большое наличие — 55 блоков. Упаковка: блок 12 кг.",
  },

  // ─── КРАСНАЯ РЫБА ────────────────────────────────────────────────────────
  {
    id: "gorbуsha-psg",
    name: "Горбуша ПСГ",
    category: "красная рыба",
    form: "потрошёная с головой",
    unit: "кг",
    emoji: "🐟",
    origin: "Камчатка / Сахалин",
    price_retail: 770,
    price_wholesale: 670,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Большое наличие — сотни мест. Поставщики: Восточное-1, ТРД. " +
      "Нежирная красная рыба. Блок 20–22 кг.",
  },
  {
    id: "gorbуsha-pbg",
    name: "Горбуша ПБГ",
    category: "красная рыба",
    form: "потрошёная без головы",
    unit: "кг",
    emoji: "🐟",
    origin: "Камчатка",
    price_retail: 920,
    price_wholesale: 800,
    min_wholesale: 22,
    in_stock: true,
    description:
      "Удобна для переработки и розничной фасовки. Производитель: ОМЕГА. Блок 22 кг.",
  },
  {
    id: "keta-bg-1s",
    name: "Кета б/г 1с",
    category: "красная рыба",
    form: "без головы, 1-й сорт",
    unit: "кг",
    emoji: "🐟",
    origin: "Камчатка",
    price_retail: 980,
    price_wholesale: 850,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Крупная лососевая рыба 1-го сорта. Высокое содержание жира, идеально для " +
      "холодного копчения. Колхоз Ленина. Блок 20 кг.",
  },
  {
    id: "keta-pbg",
    name: "Кета ПБГ",
    category: "красная рыба",
    form: "потрошёная без головы",
    unit: "кг",
    emoji: "🐟",
    origin: "Сахалин / Приморье",
    price_retail: 690,
    price_wholesale: 600,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Большое наличие. Поставщики: САКУРА, Оха, ТРД. Вес особи 2–4 кг. Блок 20–22 кг.",
  },
  {
    id: "kijuch-pbg",
    name: "Кижуч ПБГ",
    category: "красная рыба",
    form: "потрошёная без головы",
    unit: "кг",
    emoji: "🐟",
    origin: "Камчатка",
    price_retail: 1090,
    price_wholesale: 950,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Крупная жирная рыба с ярким вкусом. Вес особи 3–6 кг. РК им. Ленина. " +
      "Большое наличие. Блок 20–26 кг.",
  },
  {
    id: "nerka-pbg",
    name: "Нерка ПБГ",
    category: "красная рыба",
    form: "потрошёная без головы",
    unit: "кг",
    emoji: "🐟",
    origin: "Камчатка",
    price_retail: 1320,
    price_wholesale: 1150,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Деликатесная красная рыба. Тёмно-красное мясо, богатое Омега-3. ВЕСТФИШ ООО. " +
      "149 мест в наличии. Блок 20 кг.",
  },
  {
    id: "forel-pbg",
    name: "Форель ПБГ",
    category: "красная рыба",
    form: "потрошёная без головы",
    unit: "кг",
    emoji: "🐟",
    origin: "Иран",
    price_retail: 1210,
    price_wholesale: 1050,
    min_wholesale: 26,
    in_stock: true,
    description:
      "Нежное мясо, минимальное содержание костей. Ограниченное количество — 1 блок 26 кг.",
  },

  // ─── БЕЛАЯ РЫБА ──────────────────────────────────────────────────────────
  {
    id: "moiva-nr",
    name: "Мойва нр",
    category: "белая рыба",
    form: "неразделанная",
    unit: "кг",
    emoji: "🐠",
    origin: "Приморье",
    price_retail: 370,
    price_wholesale: 320,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Огромное наличие — более 400 мест. Идеальна для жарки, копчения и пивных закусок. " +
      "Смелое, Модуль-97. Блок 20–22 кг.",
  },
  {
    id: "korushka-m",
    name: "Корюшка нр (средняя)",
    category: "белая рыба",
    form: "неразделанная, размер М",
    unit: "кг",
    emoji: "🐠",
    origin: "Приморье / Сахалин",
    price_retail: 630,
    price_wholesale: 550,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Корюшка среднего размера. СОГЖОЙ, САХРЕСУРС. Большое наличие. Блок 20 кг.",
  },
  {
    id: "korushka-17",
    name: "Корюшка нр 17+",
    category: "белая рыба",
    form: "неразделанная, 17 см+",
    unit: "кг",
    emoji: "🐠",
    origin: "Сахалин",
    price_retail: 520,
    price_wholesale: 450,
    min_wholesale: 22,
    in_stock: true,
    description: "Крупная корюшка от 17 см. ОМЕГА. 54 места в наличии. Блок 22 кг.",
  },
  {
    id: "korushka-21",
    name: "Корюшка нр 21+",
    category: "белая рыба",
    form: "неразделанная, 21 см+",
    unit: "кг",
    emoji: "🐠",
    origin: "Приморье",
    price_retail: 690,
    price_wholesale: 600,
    min_wholesale: 20,
    in_stock: true,
    description: "Отборная корюшка от 21 см. ТРД, САХРЕСУРС. Ограниченное количество.",
  },
  {
    id: "kambala-dv",
    name: "Камбала ДВ",
    category: "белая рыба",
    form: "неразделанная",
    unit: "кг",
    emoji: "🐠",
    origin: "Приморье",
    price_retail: 210,
    price_wholesale: 180,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Дальневосточная камбала. Нежирное белое мясо. РК им. Ленина. 52 места. Блок 20 кг.",
  },
  {
    id: "seld-nr",
    name: "Сельдь нр",
    category: "белая рыба",
    form: "неразделанная",
    unit: "кг",
    emoji: "🐠",
    origin: "Приморье",
    price_retail: 120,
    price_wholesale: 100,
    min_wholesale: 22,
    in_stock: true,
    description: "Свежемороженая сельдь для засолки и копчения. Баранов К.А. Блок 22 кг.",
  },
  {
    id: "kunzha-nr",
    name: "Кунджа нр",
    category: "белая рыба",
    form: "неразделанная",
    unit: "кг",
    emoji: "🐠",
    origin: "Камчатка / Приморье",
    price_retail: 580,
    price_wholesale: 500,
    min_wholesale: 15,
    in_stock: true,
    description:
      "Редкая дальневосточная рыба семейства лососевых. РК им. Ленина, Восточное-1. Блок 13–22 кг.",
  },
  {
    id: "golec-nr",
    name: "Голец нр",
    category: "белая рыба",
    form: "неразделанная",
    unit: "кг",
    emoji: "🐠",
    origin: "Камчатка",
    price_retail: 630,
    price_wholesale: 550,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Мясо лососевого типа, нежный вкус. Ограниченное количество. РК им. Ленина. Блок 20–29 кг.",
  },
  {
    id: "moloki",
    name: "Молоки лососевые",
    category: "белая рыба",
    form: "замороженные",
    unit: "кг",
    emoji: "🐠",
    origin: "Камчатка / Сахалин",
    price_retail: 580,
    price_wholesale: 500,
    min_wholesale: 11,
    in_stock: true,
    description:
      "Молоки горбуши, кеты, кижуча. ТРД, ОМЕГА, ДАГИ. Большое наличие. Блок 11–22 кг.",
  },
  {
    id: "golovy-losos",
    name: "Головы лососевые",
    category: "белая рыба",
    form: "замороженные",
    unit: "кг",
    emoji: "🐠",
    origin: "Камчатка / Сахалин",
    price_retail: 180,
    price_wholesale: 150,
    min_wholesale: 20,
    in_stock: true,
    description:
      "Головы горбуши, кеты, кижуча. Идеальны для ухи. Восточное-1, РК им. Ленина. " +
      "Большое наличие. Блок 20–22 кг.",
  },

  // ─── МОРЕПРОДУКТЫ ────────────────────────────────────────────────────────
  {
    id: "botan-s",
    name: "Ботан S",
    category: "морепродукты",
    form: "варёно-мороженый, целый",
    unit: "кг",
    emoji: "🦐",
    origin: "Россия",
    price_retail: 1500,
    price_wholesale: 1300,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Пятнистая креветка «Ботан» (Pandalus platyceros), размер S. " +
      "Нежное сладкое мясо. 20 мест в наличии. Блок 12 кг.",
  },
  {
    id: "botan-l",
    name: "Ботан L",
    category: "морепродукты",
    form: "варёно-мороженый, целый",
    unit: "кг",
    emoji: "🦐",
    origin: "Россия",
    price_retail: 3450,
    price_wholesale: 3000,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Пятнистая креветка «Ботан», размер L. Крупная, мясистая. " +
      "Ограниченное количество — 1 блок 12 кг.",
  },
  {
    id: "botan-xl",
    name: "Ботан XL",
    category: "морепродукты",
    form: "варёно-мороженый, целый",
    unit: "кг",
    emoji: "🦐",
    origin: "Россия",
    price_retail: 3800,
    price_wholesale: 3300,
    min_wholesale: 12,
    in_stock: true,
    description:
      "Пятнистая креветка «Ботан», размер XL. Premium-класс. " +
      "Ограниченное количество — 1 блок 12 кг.",
  },
];

// ─── ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ──────────────────────────────────────────────────

/** Возвращает все уникальные категории каталога */
function getCategories() {
  const cats = [...new Set(CATALOG.map((p) => p.category))];
  return cats;
}

/** Фильтр по категории; "all" = все товары */
function filterByCategory(cat) {
  if (cat === "all") return CATALOG;
  return CATALOG.filter((p) => p.category === cat);
}

/** Находит товар по id */
function getProductById(id) {
  return CATALOG.find((p) => p.id === id) || null;
}

/** Форматирует число как цену: 3200 → "3 200 ₽" */
function formatPrice(n) {
  return n.toLocaleString("ru-RU") + " ₽";
}
