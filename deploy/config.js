// On AWS, everything is behind one address: the web shop here, orders at /api,
// and Keycloak at /realms. So the addresses are this page's own, plus a path.
window.SHOP_CONFIG = {
  keycloak: window.location.origin + "/realms/shop",
  clientId: "shop-app",
  orders: window.location.origin + "/api",
};
