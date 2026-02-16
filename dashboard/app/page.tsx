export default function Dashboard() {
  return (
    <main style={{ padding: "40px", fontFamily: "sans-serif" }}>
      <h1> User Persona Dashboard</h1>

      <section style={{ marginTop: "30px" }}>
        <h2>Current Persona</h2>
        <p>Loading...</p>
      </section>

      <section style={{ marginTop: "30px" }}>
        <h2>Green Computing Metrics 🌱</h2>
        <ul>
          <li>Energy saved: —</li>
          <li>Efficient products viewed: —</li>
        </ul>
      </section>

      <section style={{ marginTop: "30px" }}>
        <h2>Event Stream</h2>
        <p>Kafka events will appear here later.</p>
      </section>
    </main>
  );
}
