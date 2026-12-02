import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api/client.js";

const GROUP = "group";
const RECONNECT_DELAYS_MS = [1000, 2000, 4000, 8000];

/** Storage key for a conversation. `peer` is a username, or null for the group chat. */
export const keyFor = (peer) => (peer ? `dm:${peer.toLowerCase()}` : GROUP);

/**
 * Connects to the server over WebSocket and keeps the chat state.
 *
 * `peer` is who you are talking to (null = everyone). Messages are stored per conversation.
 * The group chat is loaded as soon as you connect; a direct chat is loaded when you open it.
 */
export function useChat({ token, me, onUnauthorized }) {
  const [status, setStatus] = useState("connecting"); // connecting | online | offline
  const [users, setUsers] = useState([]);
  const [peer, setPeer] = useState(null);
  const [store, setStore] = useState({});
  const [unread, setUnread] = useState({});
  const [notice, setNotice] = useState("");

  const socketRef = useRef(null);
  const peerRef = useRef(null); // latest `peer`, readable inside socket callbacks
  const loadedRef = useRef(new Set()); // conversations whose history is already loaded
  const callHandlerRef = useRef(null);

  const loadHistory = useCallback(
    async (withPeer) => {
      const query = withPeer ? `?peer=${encodeURIComponent(withPeer)}` : "";
      try {
        const rows = await api(`/messages${query}`, { token });
        loadedRef.current.add(keyFor(withPeer));
        setStore((prev) => ({ ...prev, [keyFor(withPeer)]: rows }));
      } catch {
        setNotice("Could not load earlier messages.");
      }
    },
    [token]
  );

  useEffect(() => {
    let socket;
    let attempt = 0;
    let timer;
    let stopped = false;

    function handleFrame(frame) {
      if (frame.type?.startsWith("call_")) {
        callHandlerRef.current?.(frame);
        return;
      }
      switch (frame.type) {
        case "welcome":
          attempt = 0;
          setStatus("online");
          setUsers(frame.users);
          setNotice("");
          // Anything sent while we were disconnected is only in the saved history.
          loadedRef.current.clear();
          loadHistory(null);
          if (peerRef.current) loadHistory(peerRef.current);
          break;
        case "presence":
          setUsers(frame.users);
          break;
        case "message":
        case "dm":
          receive(frame);
          break;
        case "error":
          setNotice(frame.message);
          break;
        default:
          break; // pong and anything unknown
      }
    }

    function receive(frame) {
      const mine = frame.from.toLowerCase() === me.toLowerCase();
      const other = mine ? frame.to : frame.from;
      const key = frame.type === "dm" ? keyFor(other) : GROUP;

      // A conversation that is not loaded yet will include this message when it is opened.
      if (loadedRef.current.has(key)) {
        setStore((prev) => ({ ...prev, [key]: [...(prev[key] || []), frame] }));
      }
      if (!mine && key !== keyFor(peerRef.current)) {
        setUnread((prev) => ({ ...prev, [key]: (prev[key] || 0) + 1 }));
      }
    }

    function connect() {
      setStatus("connecting");
      const scheme = window.location.protocol === "https:" ? "wss" : "ws";
      socket = new WebSocket(`${scheme}://${window.location.host}/ws?token=${encodeURIComponent(token)}`);
      socketRef.current = socket;

      socket.onmessage = (event) => handleFrame(JSON.parse(event.data));
      socket.onclose = (event) => {
        setStatus("offline");
        setUsers([]);
        if (stopped) return;
        if (event.code === 4401) return onUnauthorized(); // token expired or invalid
        if (event.code === 4409) setNotice("This account is already open in another tab or window.");
        const delay = RECONNECT_DELAYS_MS[Math.min(attempt++, RECONNECT_DELAYS_MS.length - 1)];
        timer = setTimeout(connect, delay);
      };
    }

    connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket.close();
    };
  }, [token, me, loadHistory, onUnauthorized]);

  // Notices fade away on their own.
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 6000);
    return () => clearTimeout(timer);
  }, [notice]);

  const openConversation = useCallback(
    (nextPeer) => {
      peerRef.current = nextPeer;
      setPeer(nextPeer);
      setUnread((prev) => ({ ...prev, [keyFor(nextPeer)]: 0 }));
      if (!loadedRef.current.has(keyFor(nextPeer))) loadHistory(nextPeer);
    },
    [loadHistory]
  );

  const send = useCallback((text) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      setNotice("You are offline. Your message was not sent.");
      return false;
    }
    const frame = peerRef.current ? { type: "dm", to: peerRef.current, text } : { type: "message", text };
    socket.send(JSON.stringify(frame));
    return true;
  }, []);

  const sendFrame = useCallback((frame) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) return false;
    socket.send(JSON.stringify(frame));
    return true;
  }, []);

  const registerCallHandler = useCallback((handler) => {
    callHandlerRef.current = handler;
    return () => {
      if (callHandlerRef.current === handler) callHandlerRef.current = null;
    };
  }, []);

  const peerUser = peer ? users.find((u) => u.username.toLowerCase() === peer.toLowerCase()) : null;

  return {
    status,
    users,
    peer,
    peerUser, // null when the peer is offline
    messages: store[keyFor(peer)] || [],
    unread,
    notice,
    dismissNotice: () => setNotice(""),
    openConversation,
    send,
    sendFrame,
    registerCallHandler,
  };
}
