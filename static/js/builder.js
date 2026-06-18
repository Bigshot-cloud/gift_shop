window.builderManager = {
  baskets: [
    { id: 'wicker', name: 'Wicker Classic', price: 15 },
    { id: 'velvet', name: 'Velvet Box', price: 25 },
    { id: 'rustic', name: 'Rustic Crate', price: 20 },
  ],
  items: [
    { id: 1, name: 'Truffle chocolate box', price: 12 },
    { id: 2, name: 'Prosecco mini', price: 18 },
    { id: 3, name: 'Artisan biscuits', price: 9 },
    { id: 4, name: 'Luxury candle', price: 22 },
  ],
  calculateTotal(selectedBasket, selectedItemIds) {
    const basket = this.baskets.find((item) => item.name === selectedBasket);
    const basePrice = basket ? basket.price : 15;
    const goodiesTotal = selectedItemIds.reduce((sum, id) => {
      const item = this.items.find((goodie) => goodie.id === id);
      return sum + (item ? item.price : 0);
    }, 0);
    return basePrice + goodiesTotal;
  }
};
