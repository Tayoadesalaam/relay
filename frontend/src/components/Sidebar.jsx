import { ChevronsUpDown, LogOut, Moon, PanelLeftClose, Phone, Sun, User, Users } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../hooks/useTheme.js";
import { keyFor } from "../hooks/useChat.js";
import Avatar from "./Avatar.jsx";
import Logo from "./Logo.jsx";

const TRANSPORT_LABEL = { tcp: "Terminal", web: "Web" };

function Badge({ count }) {
  return count > 0 ? <span className="badge">{count > 99 ? "99+" : count}</span> : null;
}

export default function Sidebar({ users, peer, unread, open, onSelect, onCall, callStatus, onClose }) {
  const { user, logout } = useAuth();
  const others = users.filter((u) => u.username.toLowerCase() !== user.username.toLowerCase());

  return (
    <aside className={`sidebar${open ? " sidebar-open" : ""}`}>
      <div className="sidebar-top">
        <Logo />
        <button type="button" className="icon-button sidebar-close" onClick={onClose} aria-label="Close sidebar">
          <PanelLeftClose size={18} />
        </button>
      </div>

      <nav className="sidebar-nav" aria-label="Conversations">
        <button
          type="button"
          className={`nav-item${peer === null ? " nav-item-active" : ""}`}
          onClick={() => onSelect(null)}
        >
          <Users size={18} />
          <span className="nav-label">Everyone</span>
          <Badge count={unread[keyFor(null)]} />
        </button>

        <h2 className="sidebar-heading">Direct messages</h2>
        {others.length === 0 && <p className="sidebar-empty">Nobody else is online yet.</p>}
        {others.map((other) => (
          <div className="nav-item-row" key={other.username}>
            <button
              type="button"
              className={`nav-item${peer && peer.toLowerCase() === other.username.toLowerCase() ? " nav-item-active" : ""}`}
              onClick={() => onSelect(other.username)}
            >
              <Avatar name={other.username} size={22} />
              <span className="nav-label">{other.username}</span>
              <span className="nav-meta">{TRANSPORT_LABEL[other.transport] || other.transport}</span>
              <Badge count={unread[keyFor(other.username)]} />
            </button>
            {other.transport === "web" && (
              <button
                type="button"
                className="icon-button sidebar-call-button"
                onClick={() => onCall(other.username)}
                disabled={callStatus !== "idle"}
                aria-label={`Audio call ${other.username}`}
                title="Start audio call"
              >
                <Phone size={16} />
              </button>
            )}
          </div>
        ))}
      </nav>

      <AccountMenu user={user} onLogout={logout} />
    </aside>
  );
}

function AccountMenu({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const [theme, toggleTheme] = useTheme();
  const box = useRef(null);

  // Close when you click anywhere else.
  useEffect(() => {
    if (!open) return;
    const close = (event) => !box.current?.contains(event.target) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  return (
    <div className="account" ref={box}>
      {open && (
        <div className="menu" role="menu">
          <Link to="/profile" className="menu-item" role="menuitem">
            <User size={16} /> Profile
          </Link>
          <button type="button" className="menu-item" role="menuitem" onClick={toggleTheme}>
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            {theme === "dark" ? "Light theme" : "Dark theme"}
          </button>
          <button type="button" className="menu-item" role="menuitem" onClick={onLogout}>
            <LogOut size={16} /> Sign out
          </button>
        </div>
      )}
      <button type="button" className="account-button" onClick={() => setOpen(!open)} aria-expanded={open}>
        <Avatar name={user.display_name} size={32} inverted />
        <span className="account-text">
          <span className="account-name">{user.display_name}</span>
          <span className="account-handle">@{user.username}</span>
        </span>
        <ChevronsUpDown size={16} />
      </button>
    </div>
  );
}
