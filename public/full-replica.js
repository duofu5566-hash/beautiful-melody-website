(function () {
  const whatsappBase = 'https://wa.me/85254912867';
  const cart = [];

  const normalize = value => (value || '').replace(/\s+/g, ' ').trim();
  const productCards = () => Array.from(document.querySelectorAll('.target-product-card'));

  function productFromCard(card) {
    const links = Array.from(card.querySelectorAll('a'));
    const nameLink = links.find(link => normalize(link.textContent)) || links[0];
    const image = card.querySelector('img');
    const priceNode = Array.from(card.querySelectorAll('p')).find(node => normalize(node.textContent).startsWith('$'));
    const specNode = Array.from(card.querySelectorAll('p')).find(node => !normalize(node.textContent).startsWith('$'));
    return {
      name: normalize(nameLink && nameLink.textContent) || (image && image.alt) || 'Peptide product',
      image: image ? image.getAttribute('src') : '',
      price: normalize(priceNode && priceNode.textContent),
      spec: normalize(specNode && specNode.textContent)
    };
  }

  function buildCart() {
    const backdrop = document.createElement('div');
    backdrop.className = 'bf-cart-backdrop';
    const drawer = document.createElement('aside');
    drawer.className = 'bf-cart-drawer';
    drawer.setAttribute('aria-label', 'Product enquiry cart');
    drawer.innerHTML = `
      <div class="bf-cart-head"><h2>Enquiry cart</h2><button class="bf-cart-close" type="button" aria-label="Close cart">×</button></div>
      <div class="bf-cart-items"></div>
      <div class="bf-cart-actions">
        <a class="bf-cart-checkout" target="_blank" rel="noopener">Send enquiry on WhatsApp</a>
        <p class="bf-cart-note">This cart prepares an enquiry only. No payment or personal data is sent to PepTide Pro.</p>
      </div>`;
    document.body.append(backdrop, drawer);
    backdrop.addEventListener('click', closeCart);
    drawer.querySelector('.bf-cart-close').addEventListener('click', closeCart);
    return { backdrop, drawer };
  }

  const cartUi = buildCart();

  function openCart() {
    cartUi.backdrop.classList.add('open');
    cartUi.drawer.classList.add('open');
    document.body.style.overflow = 'hidden';
  }

  function closeCart() {
    cartUi.backdrop.classList.remove('open');
    cartUi.drawer.classList.remove('open');
    document.body.style.overflow = '';
  }

  function renderCart() {
    const items = cartUi.drawer.querySelector('.bf-cart-items');
    const toggle = document.getElementById('bf-cart-toggle');
    let count = toggle && toggle.querySelector('.bf-cart-count');
    if (toggle && !count) {
      count = document.createElement('span');
      count.className = 'bf-cart-count';
      toggle.appendChild(count);
    }
    if (count) {
      count.textContent = String(cart.length);
      count.classList.toggle('visible', cart.length > 0);
    }
    if (!cart.length) {
      items.innerHTML = '<p class="bf-cart-empty">Your enquiry cart is empty.</p>';
    } else {
      items.innerHTML = cart.map((item, index) => `
        <div class="bf-cart-item">
          <img src="${item.image}" alt="">
          <div><strong>${item.name}</strong><span>${item.spec}${item.price ? ` · ${item.price}` : ''}</span></div>
          <button class="bf-cart-remove" type="button" data-index="${index}" aria-label="Remove ${item.name}">×</button>
        </div>`).join('');
      items.querySelectorAll('.bf-cart-remove').forEach(button => {
        button.addEventListener('click', () => {
          cart.splice(Number(button.dataset.index), 1);
          renderCart();
        });
      });
    }
    const summary = cart.length
      ? cart.map((item, index) => `${index + 1}. ${item.name}${item.spec ? ` — ${item.spec}` : ''}`).join('\n')
      : 'Please send the peptide price list, MOQ, COA and product documents.';
    const message = `Hi PepTide Pro, I came from bfmedi.com. Here is my inquiry list:\n${summary}`;
    cartUi.drawer.querySelector('.bf-cart-checkout').href = `${whatsappBase}?text=${encodeURIComponent(message)}`;
  }

  function showToast(message) {
    let toast = document.querySelector('.bf-toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.className = 'bf-toast';
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => toast.classList.remove('show'), 1800);
  }

  productCards().forEach(card => {
    const addButton = Array.from(card.querySelectorAll('button')).find(button => /add to cart/i.test(button.textContent));
    if (!addButton) return;
    addButton.dataset.cartBound = 'true';
    addButton.addEventListener('click', () => {
      const product = productFromCard(card);
      if (!cart.some(item => item.name === product.name)) cart.push(product);
      renderCart();
      showToast(`${product.name} added to enquiry cart`);
    });
  });

  const cartToggle = document.getElementById('bf-cart-toggle');
  if (cartToggle) cartToggle.addEventListener('click', openCart);
  renderCart();

  const search = document.querySelector('header input[placeholder*="Search"]');
  if (search) {
    search.setAttribute('aria-label', 'Search products');
    search.addEventListener('input', () => {
      const query = search.value.toLowerCase().trim();
      productCards().forEach(card => {
        card.hidden = Boolean(query) && !normalize(card.textContent).toLowerCase().includes(query);
      });
    });
  }

  const productsSection = document.getElementById('products');
  if (productsSection) {
    const sectionProductCards = () => Array.from(productsSection.querySelectorAll('.target-product-card'));
    const categoryButtons = Array.from(productsSection.querySelectorAll('.flex.flex-wrap.border-b button'));
    const categoryTests = [
      () => true,
      text => /retatrut|tirzepat|semaglut|bpc|vip/i.test(text),
      text => /blend|cjc|ipamorelin/i.test(text),
      text => /vilon|vesugen|vesilute|thym|testagen/i.test(text),
      text => /melanota/i.test(text),
      text => /ghk|snap|cosmetic/i.test(text)
    ];
    categoryButtons.forEach((button, index) => {
      button.addEventListener('click', () => {
        categoryButtons.forEach(item => {
          item.classList.remove('border-[rgb(33,36,42)]', 'text-[rgb(33,36,42)]');
          item.classList.add('border-transparent', 'text-gray-500');
        });
        button.classList.remove('border-transparent', 'text-gray-500');
        button.classList.add('border-[rgb(33,36,42)]', 'text-[rgb(33,36,42)]');
        const test = categoryTests[index] || categoryTests[0];
        sectionProductCards().forEach(card => { card.hidden = !test(normalize(card.textContent)); });
      });
    });
  }

  const mobileToggle = document.getElementById('bf-mobile-toggle');
  const desktopNav = document.querySelector('header nav.hidden') || document.querySelector('header nav:not(.bf-language-fallback)');
  if (mobileToggle && desktopNav) {
    const mobileMenu = document.createElement('div');
    mobileMenu.className = 'bf-mobile-menu';
    const nav = document.createElement('nav');
    nav.innerHTML = Array.from(desktopNav.querySelectorAll('a')).map(link => link.outerHTML).join('');
    const languages = document.createElement('div');
    languages.className = 'bf-mobile-languages';
    languages.innerHTML = Array.from(document.querySelectorAll('.bf-language-list a')).map(link => link.outerHTML).join('');
    mobileMenu.append(nav, languages);
    document.querySelector('header').appendChild(mobileMenu);
    mobileToggle.addEventListener('click', () => {
      const open = mobileMenu.classList.toggle('open');
      mobileToggle.setAttribute('aria-expanded', String(open));
    });
    mobileMenu.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
      mobileMenu.classList.remove('open');
      mobileToggle.setAttribute('aria-expanded', 'false');
    }));
  }

  const hero = document.getElementById('home');
  if (hero) {
    const cards = productCards().slice(0, 20).map(productFromCard);
    const heroImage = hero.querySelector('.hidden.md\\:block img');
    const heroName = hero.querySelector('.hidden.md\\:block a.line-clamp-1');
    const heroLink = heroName;
    const heroMeta = hero.querySelector('.hidden.md\\:block p.text-xs');
    const previous = hero.querySelector('button[aria-label="Previous product"]');
    const next = hero.querySelector('button[aria-label="Next product"]');
    let slide = 0;
    const paint = () => {
      if (!cards.length || !heroImage) return;
      const item = cards[slide];
      heroImage.src = item.image;
      heroImage.alt = item.name;
      if (heroName) heroName.textContent = item.name;
      if (heroLink) {
        const card = productCards()[slide];
        const href = card && card.querySelector('a') && card.querySelector('a').getAttribute('href');
        if (href) heroLink.setAttribute('href', href);
      }
      if (heroMeta) heroMeta.textContent = `${item.spec}${item.price ? ` · ${item.price}` : ''}`;
    };
    if (previous) previous.addEventListener('click', () => { slide = (slide - 1 + cards.length) % cards.length; paint(); });
    if (next) next.addEventListener('click', () => { slide = (slide + 1) % cards.length; paint(); });
  }

  const contactForm = document.getElementById('bf-contact-form');
  if (contactForm) {
    contactForm.addEventListener('submit', event => {
      event.preventDefault();
      const data = new FormData(contactForm);
      const name = String(data.get('name') || '').trim();
      const company = String(data.get('company') || '').trim();
      const inquiry = String(data.get('inquiry') || '').trim();
      const message = String(data.get('comment') || '').trim();
      if (!name || !company || !inquiry || !message) return;
      const text = `Hi PepTide Pro, I came from bfmedi.com (Contact Form):\nName: ${name}\nCompany/Country: ${company}\nInquiry type: ${inquiry}\nMessage: ${message}`;
      window.open(`${whatsappBase}?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
    });
  }

  document.querySelectorAll('a[href^="#"]').forEach(link => {
    link.addEventListener('click', event => {
      const target = document.querySelector(link.getAttribute('href'));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
})();
