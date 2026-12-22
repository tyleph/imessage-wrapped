export function Stats({ items }: { items: (string | number)[][] }) {
  return (
    <div className="metrics">
      {items.map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <h3>{v}</h3>
        </div>
      ))}
    </div>
  );
}
