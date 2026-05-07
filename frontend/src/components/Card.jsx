export function Card({ icon: Icon, title, children, action, className = "" }) {
  return (
    <section className={`card ${className}`.trim()}>
      <div className="card-head">
        <div className="card-title">
          <Icon size={18} />
          <h2>{title}</h2>
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}
