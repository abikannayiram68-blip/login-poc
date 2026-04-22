const { useEffect, useMemo, useState } = React;

const API = "http://127.0.0.1:5000/api";

async function apiFetch(path, method = "GET", body) {
  const res = await fetch(`${API}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  return res.json();
}

function App() {
  const [mode, setMode] = useState("login");
  const [message, setMessage] = useState({ type: "", text: "" });
  const [loading, setLoading] = useState(false);
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("nexauth_user") || "null");
    } catch {
      return null;
    }
  });

  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [registerForm, setRegisterForm] = useState({
    name: "",
    email: "",
    password: "",
  });
  const [updateForm, setUpdateForm] = useState({ name: "", password: "" });
  const [showLoginPwd, setShowLoginPwd] = useState(false);
  const [showRegisterPwd, setShowRegisterPwd] = useState(false);
  const [showUpdatePwd, setShowUpdatePwd] = useState(false);

  useEffect(() => {
    if (user) localStorage.setItem("nexauth_user", JSON.stringify(user));
    else localStorage.removeItem("nexauth_user");
  }, [user]);

  const dashDate = useMemo(() => {
    if (!user?.created_at) return "—";
    return new Date(user.created_at).toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  }, [user]);

  function showMsg(type, text) {
    setMessage({ type, text });
    setTimeout(() => setMessage({ type: "", text: "" }), 3000);
  }

  function toggleMode() {
    setMode((prev) => (prev === "login" ? "register" : "login"));
    setMessage({ type: "", text: "" });
    setShowLoginPwd(false);
    setShowRegisterPwd(false);
  }

  function validateEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }

  const strength = useMemo(() => {
    const val = registerForm.password || "";
    const score = [
      val.length >= 8,
      /[A-Z]/.test(val),
      /[0-9]/.test(val),
      /[^A-Za-z0-9]/.test(val),
    ].filter(Boolean).length;
    const levels = [
      { width: "0%", color: "transparent", text: "" },
      { width: "25%", color: "#fb7185", text: "Weak" },
      { width: "50%", color: "#fbbf24", text: "Fair" },
      { width: "75%", color: "#38bdf8", text: "Good" },
      { width: "100%", color: "#34d399", text: "Strong" },
    ];
    return levels[score];
  }, [registerForm.password]);

  async function onRegister(e) {
    e.preventDefault();
    if (!registerForm.name.trim()) return showMsg("error", "Name is required");
    if (!validateEmail(registerForm.email)) return showMsg("error", "Invalid email");
    if (registerForm.password.length < 8) return showMsg("error", "Password min 8 chars");
    setLoading(true);
    try {
      const data = await apiFetch("/register", "POST", registerForm);
      if (!data.success) return showMsg("error", data.message || "Register failed");
      showMsg("success", "Account created");
      setMode("login");
      setRegisterForm({ name: "", email: "", password: "" });
      setShowRegisterPwd(false);
    } catch {
      showMsg("error", "Server error");
    } finally {
      setLoading(false);
    }
  }

  async function onLogin(e) {
    e.preventDefault();
    if (!validateEmail(loginForm.email)) return showMsg("error", "Invalid email");
    if (!loginForm.password) return showMsg("error", "Password is required");
    setLoading(true);
    try {
      const data = await apiFetch("/login", "POST", loginForm);
      if (!data.success) return showMsg("error", data.message || "Login failed");
      setUser(data.user);
      setUpdateForm({ name: data.user.name || "", password: "" });
      setShowLoginPwd(false);
      showMsg("success", "Login successful");
    } catch {
      showMsg("error", "Server error");
    } finally {
      setLoading(false);
    }
  }

  async function onUpdate(e) {
    e.preventDefault();
    if (!user?.id) return;
    if (!updateForm.name.trim()) return showMsg("error", "Name is required");
    setLoading(true);
    try {
      const body = { name: updateForm.name.trim() };
      if (updateForm.password) body.password = updateForm.password;
      const data = await apiFetch(`/user/${user.id}`, "PUT", body);
      if (!data.success) return showMsg("error", data.message || "Update failed");
      setUser(data.user);
      setUpdateForm({ name: data.user.name || "", password: "" });
      setShowUpdatePwd(false);
      showMsg("success", "Profile updated");
    } catch {
      showMsg("error", "Server error");
    } finally {
      setLoading(false);
    }
  }

  async function onDelete() {
    if (!user?.id) return;
    if (!window.confirm("Delete account permanently?")) return;
    setLoading(true);
    try {
      const data = await apiFetch(`/user/${user.id}`, "DELETE");
      if (!data.success) return showMsg("error", data.message || "Delete failed");
      setUser(null);
      setLoginForm({ email: "", password: "" });
      showMsg("success", "Account deleted");
    } catch {
      showMsg("error", "Server error");
    } finally {
      setLoading(false);
    }
  }

  function onLogout() {
    setUser(null);
    setLoginForm({ email: "", password: "" });
    setShowLoginPwd(false);
    showMsg("success", "Logged out");
  }

  if (user) {
    return (
      <div className="dashboard">
        <div className="dash-card">
          <h2>Hello, {user.name}</h2>
          <p>{user.email}</p>
          <p>Member since: {dashDate}</p>
          {message.text ? <div className={`message ${message.type}`}>{message.text}</div> : null}
          <form onSubmit={onUpdate}>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type="text"
                  value={updateForm.name}
                  onChange={(e) => setUpdateForm((s) => ({ ...s, name: e.target.value }))}
                  placeholder="Name"
                />
              </div>
            </div>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type={showUpdatePwd ? "text" : "password"}
                  value={updateForm.password}
                  onChange={(e) => setUpdateForm((s) => ({ ...s, password: e.target.value }))}
                  placeholder="New password (optional)"
                />
                <button className="eye-btn" type="button" onClick={() => setShowUpdatePwd((v) => !v)}>
                  {showUpdatePwd ? "🙈" : "👁"}
                </button>
              </div>
            </div>
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Please wait..." : "Update"}
            </button>
            <button className="action-btn" type="button" onClick={() => setShowUpdatePwd((v) => !v)}>
              {showUpdatePwd ? "Hide" : "Show"} password
            </button>
          </form>
          <div className="action-row">
            <button className="action-btn danger" type="button" onClick={onDelete} disabled={loading}>
              Delete Account
            </button>
            <button className="action-btn" type="button" onClick={onLogout}>
              Logout
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="scene">
      <div className="card">
        <h2>{mode === "login" ? "Login" : "Register"}</h2>
        {message.text ? <div className={`message ${message.type}`}>{message.text}</div> : null}

        {mode === "login" ? (
          <form onSubmit={onLogin}>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type="email"
                  value={loginForm.email}
                  onChange={(e) => setLoginForm((s) => ({ ...s, email: e.target.value }))}
                  placeholder="Email"
                />
              </div>
            </div>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type={showLoginPwd ? "text" : "password"}
                  value={loginForm.password}
                  onChange={(e) => setLoginForm((s) => ({ ...s, password: e.target.value }))}
                  placeholder="Password"
                />
                <button className="eye-btn" type="button" onClick={() => setShowLoginPwd((v) => !v)}>
                  {showLoginPwd ? "🙈" : "👁"}
                </button>
              </div>
            </div>
            <button className="action-btn" type="button" onClick={() => setShowLoginPwd((v) => !v)}>
              {showLoginPwd ? "Hide" : "Show"} password
            </button>
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Please wait..." : "Sign In"}
            </button>
          </form>
        ) : (
          <form onSubmit={onRegister}>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type="text"
                  value={registerForm.name}
                  onChange={(e) => setRegisterForm((s) => ({ ...s, name: e.target.value }))}
                  placeholder="Name"
                />
              </div>
            </div>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type="email"
                  value={registerForm.email}
                  onChange={(e) => setRegisterForm((s) => ({ ...s, email: e.target.value }))}
                  placeholder="Email"
                />
              </div>
            </div>
            <div className="field-group">
              <div className="input-wrap">
                <input
                  type={showRegisterPwd ? "text" : "password"}
                  value={registerForm.password}
                  onChange={(e) => setRegisterForm((s) => ({ ...s, password: e.target.value }))}
                  placeholder="Password"
                />
                <button className="eye-btn" type="button" onClick={() => setShowRegisterPwd((v) => !v)}>
                  {showRegisterPwd ? "🙈" : "👁"}
                </button>
              </div>
            </div>
            <button className="action-btn" type="button" onClick={() => setShowRegisterPwd((v) => !v)}>
              {showRegisterPwd ? "Hide" : "Show"} password
            </button>
            <div className="strength-bar">
              <div className="strength-fill" style={{ width: strength.width, background: strength.color }} />
            </div>
            <span className="strength-label" style={{ color: strength.color }}>{strength.text}</span>
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Please wait..." : "Create Account"}
            </button>
          </form>
        )}

        <button className="link-btn" type="button" onClick={toggleMode}>
          {mode === "login" ? "Create Account" : "Back to Login"}
        </button>
      </div>
    </div>
  );
}

function mountReactApp() {
  const rootElement = document.getElementById("reactRoot");
  if (!rootElement) return;
  const root = ReactDOM.createRoot(rootElement);
  root.render(<App />);
}

mountReactApp();
