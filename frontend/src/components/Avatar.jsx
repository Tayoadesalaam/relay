/** A circle with the person's first letter. No images needed. */
export default function Avatar({ name, size = 28, inverted = false }) {
  return (
    <span
      className={`avatar${inverted ? " avatar-inverted" : ""}`}
      style={{ width: size, height: size, fontSize: size * 0.45 }}
      aria-hidden="true"
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}
