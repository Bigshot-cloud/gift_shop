function pageState() {
  return {
    cartOpen: false,
    mobileMenuOpen: false,
    searchOpen: false,
    cart: [],
    cartTotalItems: 0,
    cartTotal: 0,
    wishlist: [],
    products: [],
    featuredProducts: [],
    occasions: ['Birthday', 'Wedding', 'Christmas', 'Valentine', 'Corporate'],
    categories: ['Birthday', 'Wedding', 'Christmas', 'Corporate', 'Romance'],
    popular_tags: ['Christmas', 'Corporate', 'Thank you', 'Birthday'],
    faqs: [
      { q: 'How long does delivery take?', a: 'Standard delivery is 2-4 working days. Express delivery is available at checkout.' },
      { q: 'Can I include a personal note?', a: 'Yes, every hamper can be personalised with a handwritten card and curated message.' },
      { q: 'Do you offer corporate discounts?', a: 'Yes — contact our concierge team for bulk gifting and corporate pricing.' },
    ],
    builder_items: [
      { id: 1, name: 'Truffle chocolate box', price: 12 },
      { id: 2, name: 'Prosecco mini', price: 18 },
      { id: 3, name: 'Artisan biscuits', price: 9 },
      { id: 4, name: 'Luxury candle', price: 22 },
    ],
    selected_basket: 'Wicker Classic',
    selected_ribbon: 'Gold Ribbon',
    builder_selected_count: 0,
    builder_total: 15,
    initPage() {
      this.products = [
        { id: 1, name: 'The Belgravia Hamper', slug: 'belgravia-hamper', price: 89, image: 'https://images.unsplash.com/photo-1549465220-1a8fb2a5fdbc?w=900&auto=format', category: 'Birthday', description: 'A beautifully styled hamper with premium treats and handcrafted details.' },
        { id: 2, name: 'Winter Blossom', slug: 'winter-blossom', price: 129, image: 'https://images.unsplash.com/photo-1607083206869-4c7672e72a8a?w=900&auto=format', category: 'Christmas', description: 'Festive luxury hamper perfect for seasonal gifting and special occasions.' },
        { id: 3, name: 'Wedding Bliss', slug: 'wedding-bliss', price: 149, image: 'https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?w=900&auto=format', category: 'Wedding', description: 'Elegant wedding hamper curated for newlyweds and celebration moments.' },
        { id: 4, name: 'Corporate Excellence', slug: 'corporate-excellence', price: 199, image: 'https://images.unsplash.com/photo-1607346257535-e1e4f31dbbbf?w=900&auto=format', category: 'Corporate', description: 'Sophisticated hamper designed for premium corporate gifting.' },
        { id: 5, name: 'Birthday Indulgence', slug: 'birthday-indulgence', price: 79, image: 'https://images.unsplash.com/photo-1606914469725-033826da3dac?w=900&auto=format', category: 'Birthday', description: 'Celebratory hamper with rich flavours and luxurious touches.' },
      ];
      this.featuredProducts = this.products.slice(0, 3);
      // Sync cart from server instead of just loading from localStorage
      cartManager.syncFromServer().then(cart => {
        this.cart = cart;
        this.updateCartTotals();
      });
      this.wishlist = wishlistManager.load();
      this.updateBuilderState();
      this.updateCartTotals();
    },
    toggleCart() {
      this.cartOpen = !this.cartOpen;
    },
    toggleSearch() {
      this.searchOpen = !this.searchOpen;
    },
    addToCartProduct(productId) {
      const product = this.products.find((item) => item.id === productId);
      if (product) {
        this.addToCart(product);
      }
    },
    addToCart(product) {
      // Add to server cart via AJAX
      cartManager.addToServerCart(product.id, 1).then(updatedCart => {
        if (updatedCart) {
          this.cart = updatedCart;
          this.updateCartTotals();
          this.cartOpen = true;
          // Show brief success message
          alert('Added to cart!');
        } else {
          // Fallback to client-side only if server fails
          const existing = this.cart.find((item) => item.id === product.id);
          if (existing) {
            existing.qty += 1;
          } else {
            this.cart.push({ ...product, qty: 1 });
          }
          this.saveCart();
          this.cartOpen = true;
        }
      });
    },
    updateCartQty(id, qty) {
      const item = this.cart.find((entry) => entry.id === id);
      if (!item) return;
      if (qty <= 0) {
        this.removeFromCart(id);
        return;
      }
      item.qty = qty;
      this.saveCart();
    },
    removeFromCart(id) {
      this.cart = this.cart.filter((item) => item.id !== id);
      this.saveCart();
    },
    saveCart() {
      cartManager.save(this.cart);
      this.updateCartTotals();
    },
    toggleWishlistProduct(productOrId) {
      const product = typeof productOrId === 'object'
        ? productOrId
        : this.products.find((item) => item.id === productOrId);
      if (product) {
        this.toggleWishlist(product);
      }
    },
    toggleWishlist(product) {
      const exists = this.wishlist.some((item) => item.id === product.id);
      if (exists) {
        this.wishlist = this.wishlist.filter((item) => item.id !== product.id);
      } else {
        this.wishlist.push(product);
      }
      wishlistManager.save(this.wishlist);
    },
    updateBuilderState() {
      this.builder_selected_count = 0;
      this.builder_total = builderManager.calculateTotal(this.selected_basket, []);
    },
    updateCartTotals() {
      this.cartTotalItems = this.cart.reduce((sum, item) => sum + (item.qty || 0), 0);
      this.cartTotal = this.cart.reduce((sum, item) => sum + item.price * item.qty, 0);
    },
  };
}
