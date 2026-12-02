import { AlertCircle, ArrowLeft, Check } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import Avatar from "../components/Avatar.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { formatJoined } from "../utils/time.js";

/** Small helper: tracks "idle / saved / error" for one form. */
function useFormStatus() {
  const [state, setState] = useState({ kind: "idle", text: "" });
  return [
    state,
    {
      saved: (text) => setState({ kind: "saved", text }),
      failed: (text) => setState({ kind: "error", text }),
      reset: () => setState({ kind: "idle", text: "" }),
    },
  ];
}

function FormMessage({ state }) {
  if (state.kind === "idle") return null;
  const isError = state.kind === "error";
  return (
    <p className={isError ? "form-error" : "form-success"} role={isError ? "alert" : "status"}>
      {isError ? <AlertCircle size={16} /> : <Check size={16} />} {state.text}
    </p>
  );
}

export default function ProfilePage() {
  const { user, token, setUser, logout } = useAuth();

  const [displayName, setDisplayName] = useState(user.display_name);
  const [bio, setBio] = useState(user.bio);
  const [profileStatus, profile] = useFormStatus();

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordStatus, password] = useFormStatus();

  async function saveProfile(event) {
    event.preventDefault();
    profile.reset();
    try {
      setUser(await api("/me", { method: "PATCH", token, body: { display_name: displayName, bio } }));
      profile.saved("Profile saved.");
    } catch (err) {
      profile.failed(err.message);
    }
  }

  async function changePassword(event) {
    event.preventDefault();
    password.reset();
    try {
      await api("/me/password", {
        method: "POST",
        token,
        body: { current_password: currentPassword, new_password: newPassword },
      });
      setCurrentPassword("");
      setNewPassword("");
      password.saved("Password updated.");
    } catch (err) {
      password.failed(err.message);
    }
  }

  return (
    <div className="page">
      <header className="page-bar">
        <Link to="/" className="back-link">
          <ArrowLeft size={18} /> Back to chat
        </Link>
        <ThemeToggle />
      </header>

      <main className="page-column">
        <div className="profile-head">
          <Avatar name={user.display_name} size={64} inverted />
          <div>
            <h1 className="page-title">{user.display_name}</h1>
            <p className="muted">
              @{user.username}. Joined {formatJoined(user.created_at)}.
            </p>
          </div>
        </div>

        <section className="section">
          <h2>Profile</h2>
          <form className="form" onSubmit={saveProfile}>
            <label className="field">
              <span>Name</span>
              <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} maxLength={40} required />
            </label>
            <label className="field">
              <span>Bio</span>
              <textarea value={bio} onChange={(e) => setBio(e.target.value)} maxLength={160} rows={3} />
              <small>{bio.length} of 160 characters.</small>
            </label>
            <FormMessage state={profileStatus} />
            <button type="submit" className="button button-primary">Save changes</button>
          </form>
        </section>

        <section className="section">
          <h2>Password</h2>
          <form className="form" onSubmit={changePassword}>
            <label className="field">
              <span>Current password</span>
              <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} autoComplete="current-password" required />
            </label>
            <label className="field">
              <span>New password</span>
              <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} autoComplete="new-password" required />
              <small>At least 8 characters.</small>
            </label>
            <FormMessage state={passwordStatus} />
            <button type="submit" className="button">Update password</button>
          </form>
        </section>

        <section className="section">
          <h2>Session</h2>
          <button type="button" className="button" onClick={logout}>Sign out</button>
        </section>
      </main>
    </div>
  );
}
