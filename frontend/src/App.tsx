import { useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL;

function App() {
  const [status, setStatus] = useState("loading...");

  useEffect(() => {
    fetch(`${API_URL}/health_check`)
      .then((res) => res.json())
      .then((data) => setStatus(data.status))
      .catch(() => setStatus("error: cannot reach backend"));
  }, []);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold">Event Ticket System</h1>
      <p className="mt-2">Backend status: {status}</p>
    </div>
  );
}

export default App;