import { useCallback, useEffect, useRef, useState } from "react";

const ICE_SERVERS = [{ urls: "stun:stun.l.google.com:19302" }];

function callId() {
  return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function useAudioCall({ me, peer, sendFrame, registerCallHandler }) {
  const [status, setStatus] = useState("idle"); // idle | incoming | ringing | connected
  const [other, setOther] = useState("");
  const [incoming, setIncoming] = useState(null);
  const [muted, setMuted] = useState(false);
  const [remoteStream, setRemoteStream] = useState(null);
  const [error, setError] = useState("");

  const pcRef = useRef(null);
  const localStreamRef = useRef(null);
  const activeCallRef = useRef(null);

  const closeMedia = useCallback((notify = false) => {
    if (notify && activeCallRef.current) {
      sendFrame({
        type: "call_end",
        to: activeCallRef.current.other,
        callId: activeCallRef.current.id,
      });
    }
    localStreamRef.current?.getTracks().forEach((track) => track.stop());
    localStreamRef.current = null;
    pcRef.current?.close();
    pcRef.current = null;
    activeCallRef.current = null;
    setMuted(false);
    setRemoteStream(null);
  }, [sendFrame]);

  const makePeerConnection = useCallback((callIdValue, otherUsername) => {
    const pc = new RTCPeerConnection({ iceServers: ICE_SERVERS });
    pcRef.current = pc;
    pc.onicecandidate = (event) => {
      if (!event.candidate) return;
      sendFrame({
        type: "call_candidate",
        to: otherUsername,
        callId: callIdValue,
        candidate: event.candidate.toJSON(),
      });
    };
    pc.ontrack = (event) => setRemoteStream(event.streams[0] || null);
    pc.onconnectionstatechange = () => {
      if (["failed", "disconnected", "closed"].includes(pc.connectionState)) {
        closeMedia(false);
        setStatus("idle");
      } else if (pc.connectionState === "connected") {
        setStatus("connected");
      }
    };
    return pc;
  }, [closeMedia, sendFrame]);

  useEffect(() => {
    return registerCallHandler((frame) => {
      if (frame.type === "call_invite") {
        setIncoming({ from: frame.from, callId: frame.callId, sdp: frame.sdp });
        setOther(frame.from);
        setStatus("incoming");
        return;
      }

      if (!activeCallRef.current || frame.callId !== activeCallRef.current.id) return;

      if (frame.type === "call_answer") {
        pcRef.current?.setRemoteDescription(frame.sdp).catch((error) => setError(error.message));
      } else if (frame.type === "call_candidate") {
        pcRef.current?.addIceCandidate(frame.candidate).catch((error) => setError(error.message));
      } else if (frame.type === "call_reject") {
        closeMedia(false);
        setStatus("idle");
        setError(`${frame.from} declined the call.`);
      } else if (frame.type === "call_end") {
        closeMedia(false);
        setStatus("idle");
      }
    });
  }, [registerCallHandler, closeMedia]);

  useEffect(() => () => closeMedia(false), [closeMedia]);

  const startCall = useCallback(async (peerOverride) => {
    const recipient = peerOverride || peer;
    if (!recipient) return;
    setError("");
    setOther(recipient);
    const id = callId();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      localStreamRef.current = stream;
      activeCallRef.current = { id, other: recipient };
      const pc = makePeerConnection(id, recipient);
      stream.getTracks().forEach((track) => pc.addTrack(track, stream));
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      if (!sendFrame({ type: "call_invite", to: recipient, callId: id, sdp: pc.localDescription.toJSON() })) {
        throw new Error("You are offline.");
      }
      setStatus("ringing");
    } catch (error) {
      closeMedia(false);
      setStatus("idle");
      setError(error.name === "NotAllowedError" ? "Microphone permission was denied." : error.message);
    }
  }, [peer, makePeerConnection, sendFrame, closeMedia]);

  const acceptCall = useCallback(async () => {
    if (!incoming) return;
    setError("");
    const id = incoming.callId;
    const caller = incoming.from;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      localStreamRef.current = stream;
      activeCallRef.current = { id, other: caller };
      const pc = makePeerConnection(id, caller);
      stream.getTracks().forEach((track) => pc.addTrack(track, stream));
      await pc.setRemoteDescription(incoming.sdp);
      const answer = await pc.createAnswer();
      await pc.setLocalDescription(answer);
      sendFrame({ type: "call_answer", to: caller, callId: id, sdp: pc.localDescription.toJSON() });
      setIncoming(null);
      setStatus("connected");
    } catch (error) {
      closeMedia(false);
      setStatus("idle");
      setIncoming(null);
      setError(error.name === "NotAllowedError" ? "Microphone permission was denied." : error.message);
    }
  }, [incoming, makePeerConnection, sendFrame, closeMedia]);

  const rejectCall = useCallback(() => {
    if (incoming) {
      sendFrame({ type: "call_reject", to: incoming.from, callId: incoming.callId });
    }
    setIncoming(null);
    setStatus("idle");
  }, [incoming, sendFrame]);

  const endCall = useCallback(() => {
    closeMedia(true);
    setStatus("idle");
  }, [closeMedia]);

  const toggleMute = useCallback(() => {
    const mutedNext = !muted;
    localStreamRef.current?.getAudioTracks().forEach((track) => {
      track.enabled = !mutedNext;
    });
    setMuted(mutedNext);
  }, [muted]);

  return {
    status,
    other,
    incoming,
    muted,
    remoteStream,
    error,
    clearError: () => setError(""),
    startCall,
    acceptCall,
    rejectCall,
    endCall,
    toggleMute,
  };
}
