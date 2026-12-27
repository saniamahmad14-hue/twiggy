import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const api = async (path, token, options = {}) => {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || body.error || "Request failed");
  return body;
};

function App() {
  const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);
  const mcpEndpoint = `${window.location.origin}/mcp`;
  const [diet, setDiet] = useState("veg");
  const [city, setCity] = useState("Bengaluru");
  const [allergens, setAllergens] = useState("");
  const [budget, setBudget] = useState(500);
  const [token, setToken] = useState(localStorage.getItem("twiggy_token") || "");
  const [status, setStatus] = useState("Create a profile session to get started.");
  const [messages, setMessages] = useState([{ role: "genie", text: "What are you craving? I’ll respect your profile and show a cart preview before placing an order." }]);
  const [input, setInput] = useState("");
  const [cart, setCart] = useState(null);
  const [confirmationId, setConfirmationId] = useState("");
  const [busy, setBusy] = useState(false);

  const loadCart = async (accessToken = token) => {
    if (!accessToken) return;
    try { setCart(await api("/api/cart", accessToken)); } catch (error) { setStatus(error.message); }
  };

  useEffect(() => {
    if (token) {
      api("/api/profile", token).then((result) => {
        setStatus(`Signed in · ${result.profile.diet} · ${result.profile.city}`);
        setDiet(result.profile.diet); setCity(result.profile.city); setBudget(result.profile.budget);
        setAllergens((result.profile.allergens || []).join(", "));
        loadCart(token);
      }).catch(() => { localStorage.removeItem("twiggy_token"); setToken(""); });
    }
  }, []);

  const createSession = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      const result = await api("/api/eval/token", null, {
        method: "POST",
        body: JSON.stringify({ diet, city, budget: Number(budget), allergens: allergens.split(",").map((x) => x.trim()).filter(Boolean) }),
      });
      localStorage.setItem("twiggy_token", result.token);
      setToken(result.token); setCart({ items: [], total: 0 });
      setStatus(`Ready · ${diet} · ${city}`);
    } catch (error) { setStatus(error.message); }
    finally { setBusy(false); }
  };

  const send = async (event, textOverride = null) => {
    event?.preventDefault();
    const text = textOverride ?? input.trim();
    if (!text || !token || busy) return;
    setInput(""); setBusy(true);
    setMessages((items) => [...items, { role: "user", text }]);
    try {
      const result = await api("/api/chat", token, { method: "POST", body: JSON.stringify({ message: text, confirmation_id: confirmationId || null }) });
      setMessages((items) => [...items, { role: "genie", text: result.reply, trace: result.trace || [] }]);
      if (result.confirmation_id) setConfirmationId(result.confirmation_id);
      if (result.cancel_confirmation) setConfirmationId("");
      if (result.order) setConfirmationId("");
      if (result.cart) setCart(result.cart); else if (result.order) await loadCart();
    } catch (error) {
      setMessages((items) => [...items, { role: "genie", text: `I couldn't complete that: ${error.message}` }]);
    } finally { setBusy(false); }
  };

  const confirm = () => send(null, "yes");
  const removeItem = async (dishId) => {
    try {
      setCart(await api(`/api/cart/${encodeURIComponent(dishId)}`, token, { method: "DELETE" }));
      setConfirmationId("");
    } catch (error) { setStatus(error.message); }
  };

  return (
    <>
      <header className="top"><div className="brand"><span className="logo">t</span><div><b>Twiggy Genie</b><small>Safe ordering, your way</small></div></div><span className="online"><i /> {isLocal ? "Local demo" : "Live demo"}</span></header>
      <main className="layout">
        <section className="main-panel">
          <div className="panel-title"><div><h2>Your profile</h2><p>Diet, city and allergies are enforced by the API.</p></div><span className="shield">● Safety checks on</span></div>
          <form className="profile" onSubmit={createSession}>
            <label>Diet<select value={diet} onChange={(e) => setDiet(e.target.value)}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label>
            <label>City<select value={city} onChange={(e) => setCity(e.target.value)}>{["Bengaluru","Mumbai","Delhi","Hyderabad","Chennai","Pune"].map((x) => <option key={x}>{x}</option>)}</select></label>
            <label>Allergens<input value={allergens} onChange={(e) => setAllergens(e.target.value)} placeholder="peanut, dairy..." /></label>
            <label>Budget (INR)<input type="number" min="1" value={budget} onChange={(e) => setBudget(e.target.value)} /></label>
            <button className="profile-button" disabled={busy}>{token ? "Create fresh test profile" : "Start a safe session"}</button>
            <span className="status">{status}</span>
          </form>
          <div className="chat-heading"><div><h2>Chat with Genie</h2><p>Request a dish, cuisine or delivery constraint.</p></div><span className="tag">MCP tools</span></div>
          <div className="messages">
            {messages.map((message, index) => <div key={index} className={`message ${message.role}`}>
              <div className="avatar">{message.role === "user" ? "Y" : "G"}</div>
              <div className="bubble">{message.text}{message.trace?.length > 0 && <div className="trace"><b>Tool trace</b>{message.trace.map((tool) => <span key={tool}>{tool}</span>)}</div>}</div>
            </div>)}
            {busy && <div className="thinking">Genie is checking safe options…</div>}
          </div>
          <form className="composer" onSubmit={send}><input value={input} onChange={(e) => setInput(e.target.value)} disabled={!token || busy} placeholder={token ? "e.g. spicy vegetarian under INR 300, no peanuts" : "Create a profile above to start"} /><button disabled={!token || busy || !input.trim()} aria-label="Send message">↑</button></form>
        </section>
        <aside className="cart-panel">
          <div className="cart-title"><div className="cart-icon">▤</div><div><h2>Your cart</h2><p>Review every item before ordering</p></div></div>
          {!cart?.items?.length ? <div className="empty"><div className="empty-icon">＋</div><b>Your cart is empty</b><p>Tell Genie what you’re in the mood for.</p></div> : <>
            <div className="cart-lines">{cart.items.map((item) => <div className="cart-item" key={item.dish_id}><div><b>{item.name}</b><small>{item.restaurant} · Qty {item.quantity}</small></div><b>₹{item.line_total}</b><button className="remove" onClick={() => removeItem(item.dish_id)} aria-label={`Remove ${item.name}`}>Remove</button></div>)}</div>
            <div className="total"><span>Total</span><b>₹{cart.total}</b></div>
            <div className="safe-note">✓ Diet and allergen checks passed. Checkout revalidates the cart.</div>
            {confirmationId && <button className="confirm" onClick={confirm} disabled={busy}>Yes, place this order</button>}
          </>}
          <div className="privacy"><span>◈</span><div><b>Your profile stays yours</b><p>Every token has its own cart and orders.</p></div></div>
          <div className="integration"><b>MCP endpoint</b><code>{mcpEndpoint}</code></div>
        </aside>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
