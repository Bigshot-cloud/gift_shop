window.wishlistManager = {
  STORAGE_KEY: 'vv_wishlist',
  load() {
    try {
      return JSON.parse(localStorage.getItem(this.STORAGE_KEY) || '[]');
    } catch (error) {
      return [];
    }
  },
  save(wishlist) {
    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(wishlist));
  }
};
