import { useEffect, useState } from "react";
import api from "./api";

const errText = (e) => {
  const d = e.response?.data;
  if (!d) return "Network error";
  if (typeof d === "string") return d;
  return Object.entries(d)
    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(" ") : v}`)
    .join(" | ");
};

function Auth({ onLoggedIn }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ company_name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      if (mode === "signup") await api.post("/auth/signup/", form);
      const { data } = await api.post("/auth/login/", {
        email: form.email,
        password: form.password,
      });
      localStorage.setItem("access", data.access);
      localStorage.setItem("refresh", data.refresh);
      onLoggedIn();
    } catch (err) {
      setError(errText(err));
    }
  };

  return (
    <div className="box">
      <h2>{mode === "login" ? "Log in" : "Create a company"}</h2>
      <form onSubmit={submit}>
        {mode === "signup" && (
          <input placeholder="Company name" value={form.company_name} onChange={set("company_name")} required />
        )}
        <input type="email" placeholder="Email" value={form.email} onChange={set("email")} required />
        <input type="password" placeholder="Password" value={form.password} onChange={set("password")} required />
        <button>{mode === "login" ? "Log in" : "Sign up"}</button>
      </form>
      {error && <p className="error">{error}</p>}
      <p>
        <a href="#" onClick={(e) => { e.preventDefault(); setMode(mode === "login" ? "signup" : "login"); }}>
          {mode === "login" ? "New company? Sign up" : "Have an account? Log in"}
        </a>
      </p>
    </div>
  );
}

function Products({ canEdit }) {
  const empty = { sku: "", name: "", cost_price: "", selling_price: "", reorder_level: 0 };
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const load = () =>
    api.get("/products/").then((r) => setItems(r.data)).catch((e) => setError(errText(e))).finally(() => setLoading(false));
  useEffect(() => { load(); }, []);

  const add = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/products/", form);
      setForm(empty);
      load();
    } catch (err) {
      setError(errText(err));
    }
  };

  const shown = items.filter((p) =>
    (p.sku + p.name).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <h3>Products</h3>
      {canEdit && (
        <form onSubmit={add} className="row">
          <input placeholder="SKU" value={form.sku} onChange={set("sku")} required />
          <input placeholder="Name" value={form.name} onChange={set("name")} required />
          <input type="number" step="0.01" min="0" placeholder="Cost price" value={form.cost_price} onChange={set("cost_price")} required />
          <input type="number" step="0.01" min="0" placeholder="Selling price" value={form.selling_price} onChange={set("selling_price")} required />
          <input type="number" min="0" placeholder="Reorder level" value={form.reorder_level} onChange={set("reorder_level")} />
          <button>Add product</button>
        </form>
      )}
      {error && <p className="error">{error}</p>}
      <input placeholder="Search by name or SKU" value={search} onChange={(e) => setSearch(e.target.value)} />
      {loading ? <p>Loading...</p> : shown.length === 0 ? <p>No products yet.</p> : (
        <table>
          <thead><tr><th>SKU</th><th>Name</th><th>Cost</th><th>Price</th><th>Reorder at</th></tr></thead>
          <tbody>
            {shown.map((p) => (
              <tr key={p.id}><td>{p.sku}</td><td>{p.name}</td><td>{p.cost_price}</td><td>{p.selling_price}</td><td>{p.reorder_level}</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function Warehouses({ canEdit }) {
  const [items, setItems] = useState([]);
  const [name, setName] = useState("");
  const [levels, setLevels] = useState(null);
  const [error, setError] = useState("");

  const load = () => api.get("/warehouses/").then((r) => setItems(r.data)).catch((e) => setError(errText(e)));
  useEffect(() => { load(); }, []);

  const add = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/warehouses/", { name });
      setName("");
      load();
    } catch (err) {
      setError(errText(err));
    }
  };
  const showStock = (w) =>
    api.get(`/stock-levels/?warehouse=${w.id}`).then((r) => setLevels({ name: w.name, rows: r.data }));

  return (
    <div>
      <h3>Warehouses</h3>
      {canEdit && (
        <form onSubmit={add} className="row">
          <input placeholder="Warehouse name" value={name} onChange={(e) => setName(e.target.value)} required />
          <button>Add warehouse</button>
        </form>
      )}
      {error && <p className="error">{error}</p>}
      {items.length === 0 ? <p>No warehouses yet.</p> : (
        <ul>
          {items.map((w) => (
            <li key={w.id}>{w.name} <button onClick={() => showStock(w)}>View stock</button></li>
          ))}
        </ul>
      )}
      {levels && (
        <div>
          <h4>Stock in {levels.name}</h4>
          {levels.rows.length === 0 ? <p>Empty.</p> : (
            <table>
              <thead><tr><th>SKU</th><th>Quantity</th></tr></thead>
              <tbody>{levels.rows.map((l) => <tr key={l.id}><td>{l.product_sku}</td><td>{l.quantity}</td></tr>)}</tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

function Movements({ user }) {
  const types = user.role === "staff" ? ["PURCHASE_IN", "SALE_OUT"] : ["PURCHASE_IN", "SALE_OUT", "TRANSFER"];
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [history, setHistory] = useState([]);
  const [type, setType] = useState("PURCHASE_IN");
  const [f, setF] = useState({ product: "", from_warehouse: "", to_warehouse: "", quantity: 1, unit_cost: "", reference_number: "" });
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const loadHistory = () => api.get("/movements/").then((r) => setHistory(r.data));
  useEffect(() => {
    api.get("/products/").then((r) => setProducts(r.data));
    api.get("/warehouses/").then((r) => setWarehouses(r.data));
    loadHistory();
  }, []);

  const needFrom = type !== "PURCHASE_IN";
  const needTo = type !== "SALE_OUT";

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setOk("");
    const payload = {
      product: Number(f.product),
      movement_type: type,
      quantity: Number(f.quantity),
      reference_number: f.reference_number,
    };
    if (needFrom) payload.from_warehouse = Number(f.from_warehouse);
    if (needTo) payload.to_warehouse = Number(f.to_warehouse);
    if (type === "PURCHASE_IN" && f.unit_cost) payload.unit_cost = f.unit_cost;
    try {
      await api.post("/movements/", payload);
      setOk("Movement recorded.");
      loadHistory();
    } catch (err) {
      setError(errText(err));
    }
  };

  const pick = (key, list, label) => (
    <select value={f[key]} onChange={set(key)} required>
      <option value="">{label}</option>
      {list.map((x) => <option key={x.id} value={x.id}>{x.sku ? `${x.sku} - ${x.name}` : x.name}</option>)}
    </select>
  );

  return (
    <div>
      <h3>Stock movements</h3>
      <form onSubmit={submit} className="row">
        <select value={type} onChange={(e) => setType(e.target.value)}>
          {types.map((t) => <option key={t}>{t}</option>)}
        </select>
        {pick("product", products, "Product")}
        {needFrom && pick("from_warehouse", warehouses, "From warehouse")}
        {needTo && pick("to_warehouse", warehouses, "To warehouse")}
        <input type="number" min="1" value={f.quantity} onChange={set("quantity")} required />
        {type === "PURCHASE_IN" && <input type="number" step="0.01" min="0" placeholder="Unit cost" value={f.unit_cost} onChange={set("unit_cost")} />}
        <input placeholder="Reference no." value={f.reference_number} onChange={set("reference_number")} />
        <button>Record</button>
      </form>
      {error && <p className="error">{error}</p>}
      {ok && <p className="ok">{ok}</p>}
      <h4>History</h4>
      {history.length === 0 ? <p>No movements yet.</p> : (
        <table>
          <thead><tr><th>Type</th><th>Product</th><th>From</th><th>To</th><th>Qty</th><th>Ref</th><th>When</th></tr></thead>
          <tbody>
            {history.map((m) => {
              const wh = (id) => warehouses.find((w) => w.id === id)?.name || "-";
              return (
                <tr key={m.id}>
                  <td>{m.movement_type}</td>
                  <td>{products.find((p) => p.id === m.product)?.sku}</td>
                  <td>{wh(m.from_warehouse)}</td><td>{wh(m.to_warehouse)}</td>
                  <td>{m.quantity}</td><td>{m.reference_number}</td>
                  <td>{new Date(m.created_at).toLocaleString()}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </div>
  );
}

function Reports() {
  const [low, setLow] = useState(null);
  const [val, setVal] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.get("/reports/low-stock/").then((r) => setLow(r.data)).catch((e) => setError(errText(e)));
    api.get("/reports/valuation/").then((r) => setVal(r.data)).catch((e) => setError(errText(e)));
  }, []);
  if (error) return <p className="error">{error}</p>;
  if (!low || !val) return <p>Loading...</p>;
  return (
    <div>
      <h3>Low-stock products</h3>
      {low.length === 0 ? <p>Nothing is low on stock.</p> : (
        <table>
          <thead><tr><th>SKU</th><th>Name</th><th>In stock</th><th>Reorder at</th></tr></thead>
          <tbody>{low.map((p) => <tr key={p.id}><td>{p.sku}</td><td>{p.name}</td><td>{p.total_stock}</td><td>{p.reorder_level}</td></tr>)}</tbody>
        </table>
      )}
      <h3>Inventory valuation (total {val.total_value})</h3>
      <table>
        <thead><tr><th>SKU</th><th>Name</th><th>Qty</th><th>Cost</th><th>Value</th></tr></thead>
        <tbody>{val.items.map((i) => <tr key={i.sku}><td>{i.sku}</td><td>{i.name}</td><td>{i.total_stock}</td><td>{i.cost_price}</td><td>{i.value}</td></tr>)}</tbody>
      </table>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [tab, setTab] = useState("products");

  const loadUser = () =>
    api.get("/auth/me/").then((r) => setUser(r.data)).catch(() => setUser(null)).finally(() => setReady(true));
  useEffect(() => {
    if (localStorage.getItem("access")) loadUser();
    else setReady(true);
  }, []);

  const logout = () => { localStorage.clear(); setUser(null); };

  if (!ready) return <p>Loading...</p>;
  if (!user) return <Auth onLoggedIn={loadUser} />;

  const canEdit = user.role !== "staff";
  const tabs = ["products", "warehouses", "movements", ...(canEdit ? ["reports"] : [])];

  return (
    <div className="app">
      <header>
        <b>StockFlow</b>
        <span>{user.email} ({user.role}) - {user.company_name}</span>
        <button onClick={logout}>Log out</button>
      </header>
      <nav>
        {tabs.map((t) => (
          <button key={t} className={t === tab ? "active" : ""} onClick={() => setTab(t)}>{t}</button>
        ))}
      </nav>
      {tab === "products" && <Products canEdit={canEdit} />}
      {tab === "warehouses" && <Warehouses canEdit={canEdit} />}
      {tab === "movements" && <Movements user={user} />}
      {tab === "reports" && canEdit && <Reports />}
    </div>
  );
}