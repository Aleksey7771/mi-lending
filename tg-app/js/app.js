/**
 * app.js — вся логика Mini App: инициализация Telegram SDK, навигация между
 * экранами, рендер списка товаров, детальной карточки, прайс-листа, контактов.
 *
 * Зависит от data.js (должен быть загружен раньше).
 */

// ─── Telegram WebApp ──────────────────────────────────────────────────────────
const tg = window.Telegram?.WebApp;

function initTelegram() {
  if (!tg) return; // запуск вне Telegram (браузер) — ок, работаем без SDK

  tg.ready();
  tg.expand(); // разворачиваем на всю высоту

  // Применяем тёмную тему через класс на body
  if (tg.colorScheme === "dark") {
    document.body.classList.add("dark");
  }

  // Слушаем смену темы (пользователь переключился)
  tg.onEvent("themeChanged", () => {
    document.body.classList.toggle("dark", tg.colorScheme === "dark");
  });
}

// ─── Онбординг ────────────────────────────────────────────────────────────────

function initOnboarding() {
  const seen = localStorage.getItem("trd_onboarding_seen");

  // Имя пользователя из Telegram
  const firstName = tg?.initDataUnsafe?.user?.first_name;
  if (firstName) {
    document.getElementById("onboarding-greeting").textContent = `Привет, ${firstName}!`;
  }

  if (!seen) {
    // Первый запуск — показываем онбординг
    SCREENS.forEach((s) => {
      document.getElementById("screen-" + s)?.classList.remove("active");
    });
    document.getElementById("screen-onboarding").classList.add("active");
  }

  document.getElementById("btn-onboarding-start")?.addEventListener("click", () => {
    localStorage.setItem("trd_onboarding_seen", "1");
    document.getElementById("screen-onboarding").classList.remove("active");
    showScreen("catalog", false);
  });
}

// ─── Навигация ────────────────────────────────────────────────────────────────

// Стек экранов: ["catalog"] | ["catalog", "product"]
const screenStack = ["catalog"];

// Все экраны приложения
const SCREENS = ["catalog", "price", "contacts", "product", "onboarding"];

/** Показываем экран по id. push=true — анимация вправо (slide-in); false — прямой переход */
function showScreen(id, push = false) {
  const incoming = document.getElementById("screen-" + id);
  if (!incoming) return;

  // Убираем классы со всех экранов
  SCREENS.forEach((s) => {
    const el = document.getElementById("screen-" + s);
    if (!el) return;
    el.classList.remove("active", "pushed");
  });

  if (push) {
    // «Пушим» текущий верхний экран влево
    const currentId = screenStack[screenStack.length - 1];
    const current = document.getElementById("screen-" + currentId);
    if (current && currentId !== id) current.classList.add("pushed");
    screenStack.push(id);
  } else {
    // Прямой переход: очищаем стек
    screenStack.length = 0;
    screenStack.push(id);
  }

  incoming.classList.add("active");

  // Telegram BackButton: показываем только когда есть куда возвращаться
  if (tg?.BackButton) {
    if (screenStack.length > 1) {
      tg.BackButton.show();
    } else {
      tg.BackButton.hide();
    }
  }
}

/** Возвращаемся на предыдущий экран */
function goBack() {
  if (screenStack.length <= 1) return;
  screenStack.pop();
  const prevId = screenStack[screenStack.length - 1];
  showScreen(prevId);
}

// ─── Инициализация навигации ──────────────────────────────────────────────────

function initNavigation() {
  // Нижние вкладки
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.screen;
      if (!target) return;

      // Снимаем активность со всех кнопок
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");

      showScreen(target, false);
    });
  });

  // Telegram BackButton (нативная кнопка «Назад»)
  tg?.BackButton?.onClick(goBack);

  // Кнопка «Назад» внутри экрана товара
  document.getElementById("back-btn")?.addEventListener("click", () => {
    goBack();
    // Возвращаем активность нижней кнопке «Каталог»
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelector('.nav-btn[data-screen="catalog"]')?.classList.add("active");
  });
}

// ─── Рендер: Список товаров ───────────────────────────────────────────────────

let currentCategory = "all"; // активная вкладка категории

function renderCategoryTabs() {
  const container = document.getElementById("category-tabs");
  if (!container) return;

  const categories = [{ key: "all", label: "Всё" }, ...getCategories().map((c) => ({
    key: c,
    label: getCategoryLabel(c),
  }))];

  container.innerHTML = categories
    .map(
      ({ key, label }) =>
        `<button class="tab${key === currentCategory ? " active" : ""}" data-cat="${key}">${label}</button>`
    )
    .join("");

  container.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentCategory = btn.dataset.cat;
      container.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderProductList();
    });
  });
}

function getCategoryLabel(cat) {
  const MAP = {
    икра: "🔴 Икра",
    "красная рыба": "🐟 Лосось",
    "белая рыба": "🐠 Белая рыба",
    морепродукты: "🦐 Морепродукты",
  };
  return MAP[cat] || cat;
}

function renderProductList() {
  const container = document.getElementById("product-list");
  if (!container) return;

  const products = filterByCategory(currentCategory);

  if (!products.length) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-icon">🔍</div>
        <div class="empty-state-text">Нет товаров в этой категории</div>
      </div>`;
    return;
  }

  container.innerHTML = products.map(renderProductCard).join("");

  // Вешаем клики
  container.querySelectorAll(".product-card").forEach((card) => {
    card.addEventListener("click", () => {
      openProductDetail(card.dataset.id);
    });
  });
}

function renderProductCard(p) {
  const oosClass = p.in_stock ? "" : " out-of-stock";
  const oosLabel = p.in_stock
    ? ""
    : `<span class="badge-oos">Нет в наличии</span>`;

  return `
    <div class="product-card${oosClass}" data-id="${p.id}">
      <div class="card-emoji">${p.emoji}</div>
      <div class="card-body">
        <div class="card-name">${p.name}</div>
        <div class="card-form">${p.form}</div>
        <div class="card-prices">
          <span class="price-tag retail">
            <span class="label">Розница</span>
            <span class="value">${formatPrice(p.price_retail)}/${p.unit}</span>
          </span>
          <span class="price-tag wholesale">
            <span class="label">Опт</span>
            <span class="value">${formatPrice(p.price_wholesale)}/${p.unit}</span>
          </span>
        </div>
        <div class="card-origin">📍 ${p.origin}</div>
        ${oosLabel}
      </div>
    </div>`;
}

// ─── Детальная карточка товара ────────────────────────────────────────────────

function openProductDetail(id) {
  const p = getProductById(id);
  if (!p) return;

  // Герой-блок: фон по категории
  const hero = document.getElementById("product-hero");
  hero.className = "product-hero hero-" + categoryToSlug(p.category);
  document.getElementById("product-emoji-large").textContent = p.emoji;
  document.getElementById("product-hero-name").textContent = p.name;
  document.getElementById("product-hero-form").textContent = p.form;
  document.getElementById("product-origin").textContent = "📍 " + p.origin;

  // Блок цен
  const priceBlock = document.getElementById("price-block");
  priceBlock.innerHTML = `
    <div class="price-row">
      <span class="price-row-label">Розничная цена</span>
      <div>
        <div class="price-row-value">${formatPrice(p.price_retail)}/${p.unit}</div>
      </div>
    </div>
    <div class="price-divider"></div>
    <div class="price-row">
      <div>
        <div class="price-row-label">Оптовая цена</div>
        <div class="price-row-hint">от ${p.min_wholesale} ${p.unit}</div>
      </div>
      <div class="price-row-value wholesale">${formatPrice(p.price_wholesale)}/${p.unit}</div>
    </div>`;

  // Описание
  document.getElementById("product-desc").innerHTML =
    `<div class="desc-text">${p.description}</div>`;

  // Кнопки
  const actionsEl = document.getElementById("product-actions");
  if (p.in_stock) {
    actionsEl.innerHTML = `
      <div class="action-buttons">
        <a class="btn-primary" href="https://t.me/${COMPANY.managerUsername}?start=${encodeURIComponent(p.name)}" target="_blank">
          Написать менеджеру
        </a>
        <button class="btn-secondary" id="btn-get-price">Запросить КП (PDF)</button>
      </div>`;

    actionsEl.querySelector("#btn-get-price")?.addEventListener("click", () => {
      openManagerChat(`Добрый день! Прошу прислать коммерческое предложение на ${p.name}.`);
    });
  } else {
    actionsEl.innerHTML = `
      <div class="oos-banner">⏳ Нет в наличии — ожидается поставка</div>
      <div class="action-buttons" style="margin-top:12px">
        <a class="btn-secondary" href="https://t.me/${COMPANY.managerUsername}?start=notify_${encodeURIComponent(p.id)}" target="_blank">
          Уведомить о поступлении
        </a>
      </div>`;
  }

  showScreen("product", true);
}

function categoryToSlug(cat) {
  const MAP = {
    икра: "ikra",
    "красная рыба": "krasnaya",
    "белая рыба": "belaya",
    морепродукты: "moreproducty",
  };
  return MAP[cat] || "belaya";
}

function openManagerChat(msg) {
  const url = `https://t.me/${COMPANY.managerUsername}?text=${encodeURIComponent(msg)}`;
  if (tg) {
    tg.openTelegramLink(url);
  } else {
    window.open(url, "_blank");
  }
}

// ─── Рендер: Прайс-лист ──────────────────────────────────────────────────────

function renderPriceList() {
  const container = document.getElementById("price-list-body");
  if (!container) return;

  document.getElementById("price-updated-label").textContent =
    "Актуально на " + COMPANY.priceUpdated;

  // Группируем по категории
  const byCategory = {};
  CATALOG.forEach((p) => {
    if (!byCategory[p.category]) byCategory[p.category] = [];
    byCategory[p.category].push(p);
  });

  container.innerHTML = Object.entries(byCategory)
    .map(([cat, items]) => {
      const rows = items
        .map((p) => {
          const oosClass = p.in_stock ? "" : " oos";
          const oosBadge = p.in_stock
            ? ""
            : `<div class="price-item-oos-badge">Нет в наличии</div>`;
          return `
            <div class="price-item${oosClass}">
              <div class="price-item-left">
                <div class="price-item-name">${p.emoji} ${p.name}</div>
                <div class="price-item-form">${p.form} · ${p.origin}</div>
                ${oosBadge}
              </div>
              <div class="price-item-right">
                <div class="price-col"><span class="price-col-label">Розн </span>${formatPrice(p.price_retail)}</div>
                <div class="price-col ws"><span class="price-col-label">Опт </span>${formatPrice(p.price_wholesale)}</div>
                <div class="price-col-label">от ${p.min_wholesale} ${p.unit}</div>
              </div>
            </div>`;
        })
        .join("");

      return `
        <div class="price-category-block">
          <div class="price-category-title">${getCategoryLabel(cat)}</div>
          ${rows}
        </div>`;
    })
    .join("");

  // Кнопка «Запросить КП»
  document.getElementById("btn-request-price")?.addEventListener("click", () => {
    openManagerChat("Добрый день! Прошу прислать актуальный прайс-лист.");
  });
}

// ─── Рендер: Контакты ─────────────────────────────────────────────────────────

function renderContacts() {
  const container = document.getElementById("contacts-body");
  if (!container) return;

  container.innerHTML = `
    <div class="info-card">
      <div class="info-card-title">О компании</div>
      <div class="info-row">
        <span class="info-row-label">Название</span>
        <span class="info-row-value">${COMPANY.fullName}</span>
      </div>
      <div class="info-row">
        <span class="info-row-label">ИНН / КПП</span>
        <span class="info-row-value">${COMPANY.inn} / ${COMPANY.kpp}</span>
      </div>
      <div class="info-row">
        <span class="info-row-label">Адрес</span>
        <span class="info-row-value">${COMPANY.address}</span>
      </div>
      <div class="info-row">
        <span class="info-row-label">Email</span>
        <span class="info-row-value"><a href="mailto:${COMPANY.email}">${COMPANY.email}</a></span>
      </div>
      <div class="info-row">
        <span class="info-row-label">Ответ</span>
        <span class="info-row-value">в течение ${COMPANY.responseTime}</span>
      </div>
    </div>

    <div class="info-card">
      <div class="info-card-title">Доставка по Владивостоку</div>
      <div class="info-row">
        <span class="info-row-label">До 20 000 ₽</span>
        <span class="info-row-value">${COMPANY.deliveryVlad}</span>
      </div>
      <div class="info-row">
        <span class="info-row-label">От ${COMPANY.deliveryFreeFrom.toLocaleString("ru-RU")} ₽</span>
        <span class="info-row-value" style="color:#18a558">Бесплатно ✓</span>
      </div>
    </div>

    <div class="cert-banner">
      <div class="cert-icon">✅</div>
      <div class="cert-text">${COMPANY.certNote}</div>
    </div>

    <div class="contact-buttons">
      <a class="btn-primary" href="https://t.me/${COMPANY.managerUsername}" target="_blank">
        Написать в Telegram
      </a>
      <a class="btn-secondary" href="tel:${COMPANY.phone.replace(/[^+\d]/g, "")}">
        ${COMPANY.phone}
      </a>
      <a class="btn-secondary" href="tel:${COMPANY.phone2.replace(/[^+\d]/g, "")}">
        ${COMPANY.phone2}
      </a>
      <button class="btn-share" id="btn-share">🔗 Поделиться с другом</button>
    </div>`;

  document.getElementById("btn-share")?.addEventListener("click", () => {
    const shareUrl = "https://t.me/MenedgerIrka_bot";
    const shareText = "Оптовый каталог морепродуктов с Дальнего Востока — икра, лосось, морепродукты по оптовым ценам";
    const url = `https://t.me/share/url?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent(shareText)}`;
    if (tg) {
      tg.openTelegramLink(url);
    } else {
      window.open(url, "_blank");
    }
  });
}

// ─── Запуск ───────────────────────────────────────────────────────────────────

function init() {
  initTelegram();
  initOnboarding();
  initNavigation();
  renderCategoryTabs();
  renderProductList();
  renderPriceList();
  renderContacts();
}

document.addEventListener("DOMContentLoaded", init);
