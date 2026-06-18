window.cartManager = {
  STORAGE_KEY: 'vv_cart',
  load() {
    try {
      return JSON.parse(localStorage.getItem(this.STORAGE_KEY) || '[]');
    } catch (error) {
      return [];
    }
  },
  save(cart) {
    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(cart));
  },
  // Sync cart from server (fetch items from Django cart)
  async syncFromServer() {
    try {
      const response = await fetch('/api/cart/', {
        headers: {
          'Accept': 'application/json'
        }
      });
      if (response.ok) {
        const data = await response.json();
        const cart = data.items.map(item => ({
          id: item.product.id,
          name: item.product.name,
          price: parseFloat(item.product.price),
          image: item.product.image,
          qty: item.quantity,
          category: item.product.category
        }));
        this.save(cart);
        return cart;
      }
    } catch (error) {
      console.error('Failed to sync cart from server:', error);
    }
    return this.load();
  },
  // Add item via server and sync
  async addToServerCart(productId, quantity = 1) {
    try {
      const response = await fetch('/api/cart/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.getCsrfToken(),
          'Accept': 'application/json'
        },
        body: JSON.stringify({ product_id: productId, quantity })
      });
      
      if (response.ok) {
        return await this.syncFromServer();
      } else {
        const errorData = await response.json().catch(() => null);
        console.error('Failed to add item to cart', errorData);
      }
    } catch (error) {
      console.error('Error adding to cart:', error);
    }
    return null;
  },
  getCsrfToken() {
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }
};
