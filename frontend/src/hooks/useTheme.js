import { useState } from "react";

/** Light/dark switch. The starting theme is set in index.html before the page paints. */
export function useTheme() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "dark");

  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("relay.theme", next);
    } catch {
      /* private mode: the theme just will not be remembered */
    }
    setTheme(next);
  }

  return [theme, toggle];
}
