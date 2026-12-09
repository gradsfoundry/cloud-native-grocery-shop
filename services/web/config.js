// Where the browser finds Keycloak and the orders service.
// These are addresses on YOUR laptop (published ports), because the code runs in your browser.
window.SHOP_CONFIG = {
  keycloak: "http://localhost:8080/realms/shop",
  clientId: "shop-app",
  orders: "http://localhost:8000",
};
