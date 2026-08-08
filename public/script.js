// ===== STATE =====
const productCtaLabels = {
  en: 'Enquire',
  de: 'Anfragen',
  es: 'Consultar',
  ru: 'Запрос',
  kk: 'Сұрау',
  uz: "So'rov",
  th: 'สอบถาม',
  'zh-hant': '諮詢',
  vi: 'Tư vấn'
};

function getPageLangCode() {
  const path = window.location.pathname.toLowerCase();
  if (path.startsWith('/zh-hant/')) return 'zh-hant';
  const pathCode = path.split('/').filter(Boolean)[0];
  if (productCtaLabels[pathCode]) return pathCode;

  const htmlLang = (document.documentElement.getAttribute('lang') || 'en').toLowerCase();
  if (htmlLang === 'zh-hant') return 'zh-hant';
  return productCtaLabels[htmlLang] ? htmlLang : 'en';
}

let currentLang = getPageLangCode();

// Apply default language on load
function applyLang() {
  document.querySelectorAll('[data-zh]').forEach(el => {
    const text = el.getAttribute('data-' + currentLang);
    if (text) el.textContent = text;
  });
  const btn = document.getElementById('langToggle');
  if (btn) btn.textContent = currentLang === 'zh' ? 'EN' : '中文';
}

function localizeProductButtons() {
  const code = getPageLangCode();
  const label = productCtaLabels[code] || productCtaLabels.en;
  document.documentElement.dataset.uiLang = code;
  document.querySelectorAll('.btn-enquire').forEach(btn => {
    btn.textContent = label;
  });
}

// ===== LANG TOGGLE =====
function toggleLang() {
  currentLang = currentLang === 'zh' ? 'en' : 'zh';
  applyLang();
}

// Apply on page load
document.addEventListener('DOMContentLoaded', () => {
  applyLang();
  localizeProductButtons();
});

// ===== MOBILE MENU =====
function toggleMenu() {
  const menu = document.getElementById('mobileMenu');
  menu.classList.toggle('open');
}

// ===== NAVBAR SCROLL =====
window.addEventListener('scroll', () => {
  const nav = document.getElementById('navbar');
  if (window.scrollY > 50) {
    nav.classList.add('scrolled');
  } else {
    nav.classList.remove('scrolled');
  }
});

// ===== PRODUCT FILTER =====
function filterProducts(cat, el) {
  // Update active tab
  document.querySelectorAll('.cat-card').forEach(c => c.classList.remove('active'));
  if (el) el.classList.add('active');

  // Filter cards with animation
  const cards = document.querySelectorAll('.product-card');
  cards.forEach((card, i) => {
    const cardCat = card.getAttribute('data-cat');
    if (cat === 'all' || cardCat === cat) {
      card.classList.remove('hidden');
      card.style.animationDelay = (i * 0.06) + 's';
      card.style.animation = 'none';
      requestAnimationFrame(() => {
        card.style.animation = '';
      });
    } else {
      card.classList.add('hidden');
    }
  });

  // Scroll to products
  if (el) {
    setTimeout(() => {
      document.getElementById('products').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
  }
}

// ===== PARTICLES =====
function createParticles() {
  const container = document.getElementById('particles');
  if (!container) return;
  const count = 30;
  for (let i = 0; i < count; i++) {
    const dot = document.createElement('div');
    // 随机选择青色/绿色/紫色粒子
    const colors = [
      `rgba(0,212,255,${(Math.random() * 0.5 + 0.2).toFixed(2)})`,
      `rgba(0,255,157,${(Math.random() * 0.4 + 0.1).toFixed(2)})`,
      `rgba(124,58,237,${(Math.random() * 0.4 + 0.1).toFixed(2)})`,
    ];
    const color = colors[Math.floor(Math.random() * colors.length)];
    const size = Math.random() * 2.5 + 0.8;
    dot.style.cssText = `
      position: absolute;
      width: ${size}px;
      height: ${size}px;
      background: ${color};
      border-radius: 50%;
      left: ${Math.random() * 100}%;
      top: ${Math.random() * 100}%;
      box-shadow: 0 0 ${size * 3}px ${color};
      animation: particleFloat ${Math.random() * 8 + 6}s ${Math.random() * 4}s ease-in-out infinite;
    `;
    container.appendChild(dot);
  }

  // Add particle animation style
  if (!document.getElementById('particle-style')) {
    const style = document.createElement('style');
    style.id = 'particle-style';
    style.textContent = `
      @keyframes particleFloat {
        0%, 100% { transform: translateY(0) translateX(0); opacity: 0.3; }
        25% { transform: translateY(-20px) translateX(10px); opacity: 0.8; }
        50% { transform: translateY(-40px) translateX(-10px); opacity: 0.5; }
        75% { transform: translateY(-20px) translateX(15px); opacity: 0.9; }
      }
    `;
    document.head.appendChild(style);
  }
}

// ===== INTERSECTION OBSERVER (scroll animations) =====
function initScrollAnimations() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08 });

  document.querySelectorAll('.feature-card, .product-card, .cat-card').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(28px)';
    el.style.transition = 'opacity .5s ease, transform .5s ease';
    observer.observe(el);
  });
}

// ===== SMOOTH ANCHOR =====
document.querySelectorAll('a[href^="#"]').forEach(link => {
  link.addEventListener('click', e => {
    const target = document.querySelector(link.getAttribute('href'));
    if (target) {
      e.preventDefault();
      const offset = 80;
      const y = target.getBoundingClientRect().top + window.scrollY - offset;
      window.scrollTo({ top: y, behavior: 'smooth' });
    }
  });
});

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
  localizeProductButtons();
  createParticles();
  initScrollAnimations();
});
