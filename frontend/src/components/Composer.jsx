import { ArrowUp } from "lucide-react";
import { useEffect, useRef, useState } from "react";

const MAX_LENGTH = 1000; // same limit as the server

export default function Composer({ placeholder, disabled, focusKey, onSend }) {
  const [text, setText] = useState("");
  const field = useRef(null);

  // Grow with the text, up to a limit.
  useEffect(() => {
    const el = field.current;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  // Jump into the box whenever the conversation changes.
  useEffect(() => {
    field.current?.focus();
  }, [focusKey]);

  function submit() {
    const value = text.trim();
    if (!value || disabled) return;
    if (onSend(value)) setText("");
  }

  function onKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  }

  const canSend = text.trim().length > 0 && !disabled;

  return (
    <div className="composer-wrap">
      <div className={`composer${disabled ? " composer-disabled" : ""}`}>
        <textarea
          ref={field}
          rows={1}
          value={text}
          maxLength={MAX_LENGTH}
          placeholder={placeholder}
          disabled={disabled}
          aria-label="Message"
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
        />
        <button type="button" className="send-button" onClick={submit} disabled={!canSend} aria-label="Send message">
          <ArrowUp size={18} />
        </button>
      </div>
    </div>
  );
}
