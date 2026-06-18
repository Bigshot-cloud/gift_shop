/**
 * Global Loading State Manager
 * Handles page loaders, button loaders, skeleton screens, and API loaders
 */

window.loadingManager = {
  pageLoaderShown: false,
  activeLoaders: new Map(),

  /**
   * Show global page loader
   */
  showPageLoader() {
    let loader = document.getElementById('page-loader');
    if (!loader) {
      loader = document.createElement('div');
      loader.id = 'page-loader';
      loader.className = 'page-loader';
      loader.innerHTML = '<div class="spinner"></div>';
      document.body.appendChild(loader);
    }
    loader.classList.remove('hidden');
    this.pageLoaderShown = true;
  },

  /**
   * Hide global page loader
   */
  hidePageLoader() {
    const loader = document.getElementById('page-loader');
    if (loader) {
      loader.classList.add('hidden');
    }
    this.pageLoaderShown = false;
  },

  /**
   * Set loading state for a button
   * @param {HTMLElement|string} buttonOrSelector - Button element or selector
   * @param {boolean} isLoading - Whether to show loading state
   * @param {string} originalText - Original button text to restore
   */
  setButtonLoading(buttonOrSelector, isLoading, originalText = null) {
    const button = typeof buttonOrSelector === 'string'
      ? document.querySelector(buttonOrSelector)
      : buttonOrSelector;

    if (!button) return;

    if (isLoading) {
      button.disabled = true;
      button.classList.add('btn-loading');
      if (!originalText && button.dataset.originalText === undefined) {
        button.dataset.originalText = button.textContent;
      }
      button.textContent = '';
    } else {
      button.disabled = false;
      button.classList.remove('btn-loading');
      const text = originalText || button.dataset.originalText || 'Submit';
      button.textContent = text;
    }
  },

  /**
   * Set loading state for all buttons in a form
   * @param {HTMLElement|string} formOrSelector - Form element or selector
   * @param {boolean} isLoading - Whether to show loading state
   */
  setFormLoading(formOrSelector, isLoading) {
    const form = typeof formOrSelector === 'string'
      ? document.querySelector(formOrSelector)
      : formOrSelector;

    if (!form) return;

    const buttons = form.querySelectorAll('button[type="submit"]');
    buttons.forEach(btn => this.setButtonLoading(btn, isLoading));
  },

  /**
   * Create skeleton loader for image containers
   * @param {HTMLElement} container - Container element
   * @param {string} width - Width (default: 100%)
   * @param {string} height - Height (default: auto based on aspect ratio)
   */
  showImageSkeleton(container, width = '100%', height = 'auto') {
    const skeleton = document.createElement('div');
    skeleton.className = 'skeleton skeleton-image';
    skeleton.style.width = width;
    skeleton.style.height = height;
    container.appendChild(skeleton);
    return skeleton;
  },

  /**
   * Hide and remove skeleton loader
   * @param {HTMLElement} skeleton - Skeleton element to remove
   */
  hideImageSkeleton(skeleton) {
    if (skeleton && skeleton.parentNode) {
      skeleton.parentNode.removeChild(skeleton);
    }
  },

  /**
   * Set input field loading state
   * @param {HTMLElement|string} inputOrSelector - Input element or selector
   * @param {boolean} isLoading - Whether to show loading state
   */
  setInputLoading(inputOrSelector, isLoading) {
    const input = typeof inputOrSelector === 'string'
      ? document.querySelector(inputOrSelector)
      : inputOrSelector;

    if (!input) return;

    if (isLoading) {
      input.classList.add('input-loading');
      input.disabled = true;
    } else {
      input.classList.remove('input-loading');
      input.disabled = false;
    }
  },

  /**
   * Show search/filter loading indicator
   * @param {HTMLElement|string} containerOrSelector - Container for the loader
   * @returns {HTMLElement} The loader element
   */
  showSearchLoader(containerOrSelector) {
    const container = typeof containerOrSelector === 'string'
      ? document.querySelector(containerOrSelector)
      : containerOrSelector;

    if (!container) return null;

    const loader = document.createElement('div');
    loader.className = 'search-loader';
    loader.innerHTML = '<div class="spinner-sm"></div><span>Searching...</span>';
    container.appendChild(loader);
    return loader;
  },

  /**
   * Remove search loader
   * @param {HTMLElement} loader - Loader element
   */
  hideSearchLoader(loader) {
    if (loader && loader.parentNode) {
      loader.parentNode.removeChild(loader);
    }
  },

  /**
   * Show inline loading text (with animated dots)
   * @param {string} text - Text to display
   * @returns {HTMLElement} The loader element
   */
  createInlineLoader(text = 'Loading') {
    const loader = document.createElement('span');
    loader.className = 'loading-text';
    loader.innerHTML = `
      ${text}
      <span class="dot"></span>
      <span class="dot"></span>
      <span class="dot"></span>
    `;
    return loader;
  },

  /**
   * Setup form auto-loader on submit
   * Automatically shows loading state when form is submitted
   * @param {HTMLElement|string} formOrSelector - Form element or selector
   */
  autoLoadFormOnSubmit(formOrSelector) {
    const form = typeof formOrSelector === 'string'
      ? document.querySelector(formOrSelector)
      : formOrSelector;

    if (!form) return;

    form.addEventListener('submit', (e) => {
      // Only show loader if form is valid
      if (form.checkValidity() !== false) {
        this.setFormLoading(form, true);
        // Auto-hide after 30 seconds (fallback)
        setTimeout(() => this.setFormLoading(form, false), 30000);
      }
    });
  },

  /**
   * Setup all form loaders on page
   */
  setupAllFormLoaders() {
    const forms = document.querySelectorAll('form[data-auto-loader="true"]');
    forms.forEach(form => this.autoLoadFormOnSubmit(form));
  },

  /**
   * Setup image lazy loading with skeletons
   */
  setupImageLoaders() {
    const images = document.querySelectorAll('img[data-src]');
    images.forEach(img => {
      const container = img.parentElement;
      const skeleton = this.showImageSkeleton(container);

      const newImg = new Image();
      newImg.onload = () => {
        this.hideImageSkeleton(skeleton);
        img.src = img.dataset.src;
        img.removeAttribute('data-src');
      };
      newImg.onerror = () => {
        this.hideImageSkeleton(skeleton);
      };
      newImg.src = img.dataset.src;
    });
  },

  /**
   * Initialize all loaders on page load
   */
  init() {
    this.hidePageLoader();
    this.setupAllFormLoaders();
    this.setupImageLoaders();
  }
};

/**
 * Show page loader before navigation
 */
document.addEventListener('click', (e) => {
  const link = e.target.closest('a:not([target="_blank"]):not([download])');
  if (link && link.href && link.href.startsWith(window.location.origin)) {
    // Show loader for same-origin links
    window.loadingManager.showPageLoader();
  }
});

/**
 * Hide page loader when page loads
 */
window.addEventListener('load', () => {
  window.loadingManager.hidePageLoader();
});

/**
 * Hide page loader on back button
 */
window.addEventListener('pageshow', () => {
  window.loadingManager.hidePageLoader();
});

/**
 * Initialize on DOM ready
 */
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => window.loadingManager.init());
} else {
  window.loadingManager.init();
}
