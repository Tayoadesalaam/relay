import { AlertCircle, Menu, Mic, MicOff, Phone, PhoneOff, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Composer from "../components/Composer.jsx";
import MessageList from "../components/MessageList.jsx";
import Sidebar from "../components/Sidebar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useAudioCall } from "../hooks/useAudioCall.js";
import { keyFor, useChat } from "../hooks/useChat.js";
import { greeting } from "../utils/time.js";

const STATUS_TEXT = { online: "Connected", connecting: "Connecting", offline: "Reconnecting" };
const TRANSPORT_NOTE = { tcp: "Using the terminal client over raw TCP", web: "Using the web app" };

export default function ChatPage() {
  const { user, token, logout } = useAuth();
  const chat = useChat({ token, me: user.username, onUnauthorized: logout });
  const call = useAudioCall({
    me: user.username,
    peer: chat.peer,
    sendFrame: chat.sendFrame,
    registerCallHandler: chat.registerCallHandler,
  });
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const isGroup = chat.peer === null;
  const peerOffline = !isGroup && chat.status === "online" && !chat.peerUser;
  const canWrite = chat.status === "online" && !peerOffline;
  const empty = chat.messages.length === 0;

  function select(peer) {
    chat.openConversation(peer);
    setSidebarOpen(false);
  }

  let subtitle;
  if (isGroup) subtitle = chat.users.length === 1 ? "Only you are online" : `${chat.users.length} online`;
  else if (chat.peerUser) subtitle = TRANSPORT_NOTE[chat.peerUser.transport];
  else subtitle = "Offline";

  let placeholder = isGroup ? "Message everyone" : `Message ${chat.peer}`;
  if (chat.status !== "online") placeholder = "Waiting for the connection";
  else if (peerOffline) placeholder = `${chat.peer} is offline`;

  return (
    <div className="app">
      <Sidebar
        users={chat.users}
        peer={chat.peer}
        unread={chat.unread}
        open={sidebarOpen}
        onSelect={select}
        onCall={(username) => {
          chat.openConversation(username);
          call.startCall(username);
          setSidebarOpen(false);
        }}
        callStatus={call.status}
        onClose={() => setSidebarOpen(false)}
      />
      {sidebarOpen && <div className="scrim" onClick={() => setSidebarOpen(false)} />}

      <main className="chat">
        <header className="chat-header">
          <button type="button" className="icon-button menu-button" onClick={() => setSidebarOpen(true)} aria-label="Open sidebar">
            <Menu size={20} />
          </button>
          <div className="chat-title">
            <h1>{isGroup ? "Everyone" : chat.peer}</h1>
            <p>{subtitle}</p>
          </div>
          {!isGroup && chat.peerUser?.transport === "web" && (
            <button
              type="button"
              className="icon-button call-button"
              onClick={call.startCall}
              disabled={call.status !== "idle"}
              aria-label={`Audio call ${chat.peer}`}
              title="Start audio call"
            >
              <Phone size={18} />
            </button>
          )}
          <span className={`status status-${chat.status}`} role="status">
            <span className="status-dot" />
            {STATUS_TEXT[chat.status]}
          </span>
        </header>

        <div className={`stage${empty ? " stage-empty" : ""}`}>
          {empty ? (
            <div className="greeting">
              <h2>{isGroup ? `${greeting()}, ${user.display_name}` : `Start a conversation with ${chat.peer}`}</h2>
              <p>{isGroup ? "Say something to everyone who is online." : "Only the two of you will see these messages."}</p>
            </div>
          ) : (
            <MessageList messages={chat.messages} me={user.username} conversationKey={keyFor(chat.peer)} />
          )}

          {chat.notice && (
            <div className="notice" role="alert">
              <AlertCircle size={16} />
              <span>{chat.notice}</span>
              <button type="button" className="icon-button" onClick={chat.dismissNotice} aria-label="Dismiss">
                <X size={14} />
              </button>
            </div>
          )}

          <Composer placeholder={placeholder} disabled={!canWrite} focusKey={keyFor(chat.peer)} onSend={chat.send} />
        </div>
      </main>
      <CallOverlay call={call} />
      <RemoteAudio stream={call.remoteStream} />
    </div>
  );
}

function RemoteAudio({ stream }) {
  const ref = useRef(null);
  useEffect(() => {
    if (ref.current) ref.current.srcObject = stream;
  }, [stream]);
  return <audio ref={ref} autoPlay />;
}

function CallOverlay({ call }) {
  if (call.status === "idle" && !call.incoming) {
    return call.error ? (
      <div className="call-notice" role="alert">
        <AlertCircle size={16} />
        <span>{call.error}</span>
        <button type="button" className="icon-button" onClick={call.clearError} aria-label="Dismiss">
          <X size={14} />
        </button>
      </div>
    ) : null;
  }

  if (call.status === "incoming" && call.incoming) {
    return (
      <div className="call-overlay" role="dialog" aria-label="Incoming audio call">
        <div className="call-card">
          <div className="call-avatar">{call.incoming.from.slice(0, 1).toUpperCase()}</div>
          <strong>{call.incoming.from}</strong>
          <p>Incoming audio call</p>
          <div className="call-actions">
            <button type="button" className="call-action call-reject" onClick={call.rejectCall} aria-label="Reject call">
              <PhoneOff size={20} />
            </button>
            <button type="button" className="call-action call-accept" onClick={call.acceptCall} aria-label="Accept call">
              <Phone size={20} />
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="call-overlay" role="dialog" aria-label="Audio call">
      <div className="call-card">
        <div className="call-avatar">{call.other.slice(0, 1).toUpperCase()}</div>
        <strong>{call.other}</strong>
        <p>{call.status === "ringing" ? "Calling…" : "Call connected"}</p>
        {call.status === "connected" && (
          <div className="call-actions">
            <button type="button" className="call-action" onClick={call.toggleMute} aria-label={call.muted ? "Unmute" : "Mute"}>
              {call.muted ? <MicOff size={20} /> : <Mic size={20} />}
            </button>
            <button type="button" className="call-action call-reject" onClick={call.endCall} aria-label="End call">
              <PhoneOff size={20} />
            </button>
          </div>
        )}
        {call.status === "ringing" && (
          <div className="call-actions">
            <button type="button" className="call-action call-reject" onClick={call.endCall} aria-label="Cancel call">
              <PhoneOff size={20} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
