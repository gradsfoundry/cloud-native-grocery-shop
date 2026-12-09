// The shop's web page. It signs people in with Keycloak (OpenID Connect, the
// "authorization code" flow with PKCE), then calls the orders service with
// the access token in an "Authorization: Bearer ..." header.
const cfg = window.SHOP_CONFIG;
const oidc = cfg.keycloak + "/protocol/openid-connect";
const here = window.location.origin + "/";
const $ = (id) => document.getElementById(id);

// ---- Signing in ----

function randomString() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes)).replace(/[+/=]/g, (c) => ({ "+": "-", "/": "_", "=": "" }[c]));
}

async function sha256base64url(text) {
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return btoa(String.fromCharCode(...new Uint8Array(hash))).replace(/[+/=]/g, (c) => ({ "+": "-", "/": "_", "=": "" }[c]));
}

async function signIn() {
  // PKCE: a one-time secret, so only this browser can swap the code for a token.
  const verifier = randomString();
  const state = randomString();
  sessionStorage.setItem("pkce_verifier", verifier);
  sessionStorage.setItem("oidc_state", state);
  const params = new URLSearchParams({
    client_id: cfg.clientId, response_type: "code", scope: "openid", redirect_uri: here,
    state, code_challenge: await sha256base64url(verifier), code_challenge_method: "S256",
  });
  window.location = oidc + "/auth?" + params;  // off to Keycloak's login page
}

async function finishSignIn(code, state) {
  // Back from Keycloak with a one-time code: swap it for tokens.
  if (state !== sessionStorage.getItem("oidc_state")) throw new Error("sign-in state didn't match: try again");
  const r = await fetch(oidc + "/token", {
    method: "POST",
    body: new URLSearchParams({
      grant_type: "authorization_code", client_id: cfg.clientId, code, redirect_uri: here,
      code_verifier: sessionStorage.getItem("pkce_verifier"),
    }),
  });
  if (!r.ok) throw new Error("couldn't get a token: " + (await r.text()));
  const tokens = await r.json();
  sessionStorage.setItem("access_token", tokens.access_token);
  sessionStorage.setItem("id_token", tokens.id_token);
  window.history.replaceState({}, "", here);  // tidy the address bar
}

function signOut() {
  const idToken = sessionStorage.getItem("id_token");
  sessionStorage.clear();
  const params = new URLSearchParams({ client_id: cfg.clientId, post_logout_redirect_uri: here });
  if (idToken) params.set("id_token_hint", idToken);
  window.location = oidc + "/logout?" + params;
}

function claims(token) {
  // The middle part of a JWT is base64url-encoded JSON. Reading it is easy;
  // CHECKING it (the signature) is the orders service's job, not the browser's.
  const part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
  return JSON.parse(atob(part));
}

// ---- Calling the orders service ----

async function api(path, options = {}) {
  const token = sessionStorage.getItem("access_token");
  const headers = { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) };
  const r = await fetch(cfg.orders + path, { ...options, headers });
  const body = await r.json().catch(() => ({}));
  if (r.status === 401 && token) { sessionStorage.removeItem("access_token"); }
  if (!r.ok) throw new Error(`${r.status}: ${body.detail ? JSON.stringify(body.detail) : r.statusText}`);
  return body;
}

function table(el, rows, columns) {
  el.innerHTML = "<tr>" + columns.map((c) => `<th>${c}</th>`).join("") + "</tr>" +
    (rows.length ? rows.map((row) => "<tr>" + columns.map((c) => `<td>${row[c]}</td>`).join("") + "</tr>").join("")
                 : `<tr><td class="muted" colspan="${columns.length}">None yet</td></tr>`);
}

async function showProducts() {
  const products = await api("/products");
  table($("products"), products, ["id", "name", "price"]);
  $("product").innerHTML = products.map((p) => `<option value="${p.id}">${p.name} (₹${p.price})</option>`).join("");
}

async function showOrders() {
  table($("orders"), await api("/orders"), ["id", "product_id", "quantity", "total", "status"]);
}

// ---- Start ----

async function start() {
  try {
    const url = new URLSearchParams(window.location.search);
    if (url.get("code")) await finishSignIn(url.get("code"), url.get("state"));

    await showProducts();
    const token = sessionStorage.getItem("access_token");
    if (!token) {
      $("who").innerHTML = '<button id="sign-in">Sign in</button>';
      $("sign-in").onclick = signIn;
      return;
    }
    const me = claims(token);
    $("who").innerHTML = `Signed in as <b>${me.preferred_username}</b> <button id="sign-out">Sign out</button>`;
    $("sign-out").onclick = signOut;
    $("signed-in").hidden = false;
    $("order-form").onsubmit = async (e) => {
      e.preventDefault();
      $("error").textContent = "";
      try {
        await api("/orders", { method: "POST", body: JSON.stringify({
          product_id: Number($("product").value), quantity: Number($("quantity").value), card_number: $("card").value }) });
        await showOrders();
      } catch (err) { $("error").textContent = err.message; }
    };
    await showOrders();
  } catch (err) {
    $("error").textContent = err.message;
  }
}

start();
