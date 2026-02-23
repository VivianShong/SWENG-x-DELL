"use client"

import { useEffect, useState } from "react";

export default function Dashboard() {

  const [users, setUsers] = useState([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [viewedUser, setViewedUser] = useState("");
  const [personas, setPersonas] = useState([]);
  const [totalEvents, setTotalEvents] = useState(0);
  const [highValueProductsViewed, setHighValueProductsViewed] = useState(0);
  const [averagePrice, setAveragePrice] = useState(0);
  const [brandDistribution, setBrandDistribution] = useState({});

  useEffect(() => {
    (async function () {
      const res = await fetch("http://localhost:8010/sessions");
      const data = await res.json();
      console.log(data["users"]);
      setUsers(data["users"]);
      setTotalUsers(data["total_users"]);
    })();


  }, []);

  useEffect(() => {
    if (users.length > 0) setViewedUser(users[0]["user_id"]);
  }, [users]);

  useEffect(() => {
    if (viewedUser != "") {
      var data: any = {};
      users.forEach((value, index) => {
        if (value["user_id"] == viewedUser) data = value;
      });
      setPersonas(data["sessions"][0]["personas"]);
      setTotalEvents(data["sessions"][0]["statistics"]["total_events"]);
      setAveragePrice(data["sessions"][0]["statistics"]["average_product_price"]);
      setHighValueProductsViewed(data["sessions"][0]["statistics"]["high_value_products_viewed"]);
      setBrandDistribution(data["sessions"][0]["statistics"]["brand_distribution"]);



    }
  }, [viewedUser]);

  const handleChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
      setViewedUser(event.target.value);
  };

  return (
    <main style={{ padding: "40px", fontFamily: "sans-serif" }}>
      <h1> User Persona Dashboard</h1>

      <section style={{ marginTop: "30px" }}>
        <h2>Select User: <select onChange={handleChange} name="selection" id="selection">
          {
            users.map((item, key) => (
              <option key={key} value={item["user_id"]}>{item["user_id"]}</option>
            ))
          }
        </select></h2>
        <h2>User-{viewedUser} 's Personas: </h2>
        {
          personas.map((item, key) => (
            <p key={key}><i>{item}</i></p>
          ))
        }
      </section>

      <section style={{ marginTop: "30px" }}>
        <h2>Other Stats</h2>
        <ul>
          <li><i>Total Events: {totalEvents}</i></li>
          <li><i>High Value Products Viewed: {highValueProductsViewed}</i></li>
          <li><i>Average Product Price: {averagePrice}</i></li>
        </ul>
        <h2>Brand Loyalty</h2>
        <ul>
          {
            Object.entries(brandDistribution).map(([key, value]) => (
              <li key={key}><i>{key}: {value}</i></li>
            ))
          }
        </ul>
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
