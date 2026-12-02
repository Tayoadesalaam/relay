import { AlertCircle } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import Logo from "../components/Logo.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { useAuth } from "../context/AuthContext.jsx";

/** One page for both sign in and registration; `mode` picks which. */
export default function AuthPage({ mode }) {
  const { login, register } = useAuth();
  const isRegister = mode === "register";

  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (isRegister) await register(username.trim(), password, displayName.trim());
      else await login(username.trim(), password);
      // On success the route guard moves us to the chat.
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <div className="auth-corner">
        <ThemeToggle />
      </div>

      <div className="auth-column">
        <Logo size={28} />
        <h1 className="auth-title">{isRegister ? "Create your account" : "Welcome back"}</h1>
        <p className="auth-lead">
          {isRegister ? "Pick a username. People will see it next to your messages." : "Sign in to join the conversation."}
        </p>

        <form className="form" onSubmit={submit}>
          <label className="field">
            <span>Username</span>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              maxLength={20}
              required
              autoFocus
            />
            {isRegister && <small>3 to 20 letters, numbers or underscores.</small>}
          </label>

          {isRegister && (
            <label className="field">
              <span>Name</span>
              <input
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                autoComplete="name"
                maxLength={40}
                placeholder="Optional"
              />
              <small>Shown in your greeting and profile. Defaults to your username.</small>
            </label>
          )}

          <label className="field">
            <span>Password</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={isRegister ? "new-password" : "current-password"}
              required
            />
            {isRegister && <small>At least 8 characters.</small>}
          </label>

          {error && (
            <p className="form-error" role="alert">
              <AlertCircle size={16} /> {error}
            </p>
          )}

          <button type="submit" className="button button-primary" disabled={busy}>
            {busy ? "Please wait" : isRegister ? "Create account" : "Sign in"}
          </button>
        </form>

        <p className="auth-switch">
          {isRegister ? "Already have an account?" : "New to Relay?"}{" "}
          <Link to={isRegister ? "/login" : "/register"}>{isRegister ? "Sign in" : "Create an account"}</Link>
        </p>
      </div>
    </div>
  );
}
