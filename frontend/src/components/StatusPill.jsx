export function StatusPill({ active, children }) {
  return <span className={active ? "pill pill-on" : "pill"}>{children}</span>;
}
