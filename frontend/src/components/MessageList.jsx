import { Fragment, useLayoutEffect, useRef } from "react";
import { dayLabel, formatTime } from "../utils/time.js";

/** Messages for one conversation. Stays pinned to the newest message unless you scroll up. */
export default function MessageList({ messages, me, conversationKey }) {
  const scroller = useRef(null);
  const pinned = useRef(true);
  const lastKey = useRef(conversationKey);

  useLayoutEffect(() => {
    if (lastKey.current !== conversationKey) {
      lastKey.current = conversationKey;
      pinned.current = true; // a different conversation starts at the bottom
    }
    const el = scroller.current;
    if (el && pinned.current) el.scrollTop = el.scrollHeight;
  }, [messages, conversationKey]);

  function onScroll() {
    const el = scroller.current;
    pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  }

  return (
    <div className="messages" ref={scroller} onScroll={onScroll}>
      <div className="messages-inner">
        {messages.map((message, index) => {
          const previous = messages[index - 1];
          const newDay = !previous || dayLabel(previous.ts) !== dayLabel(message.ts);
          const mine = message.from.toLowerCase() === me.toLowerCase();
          const startsRun = newDay || previous.from !== message.from;

          return (
            <Fragment key={`${message.ts}-${index}`}>
              {newDay && <div className="day-divider">{dayLabel(message.ts)}</div>}
              <div className={`message ${mine ? "message-mine" : "message-theirs"}${startsRun ? " message-first" : ""}`}>
                {!mine && startsRun && <div className="message-author">{message.from}</div>}
                <div className="message-body">
                  <span className="message-text">{message.text}</span>
                  <time className="message-time" dateTime={message.ts}>
                    {formatTime(message.ts)}
                  </time>
                </div>
              </div>
            </Fragment>
          );
        })}
      </div>
    </div>
  );
}
