"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useApi } from "../../lib/useApi";

export default function Dashboard() {
  const { apiJson, authReady, userEmail, signOut } = useApi();
  const [health, setHealth] = useState(null);

  useEffect(() => {
    if (!authReady) return;
    apiJson("/health")
      .then(setHealth)
      .catch(() => setHealth({ api: "unreachable" }));
  }, [authReady, apiJson]);

  return (
    <>
      <nav className="sitenav">
        <h1><Link href="/" style={{ color: "inherit", textDecoration: "none" }}>UnderDrafter</Link></h1>
        <span className="spacer" />
        {userEmail ? (
          <>
            <span>{userEmail}</span>
            <button className="linkish" onClick={signOut}>Sign out</button>
          </>
        ) : null}
      </nav>

      <main className="site">
        <section className="section">
          <h2>Dashboard</h2>
          <p className="sectionlede">
            The map editor is coming online: upload a blank form, review its
            detected fields, freeze the map, fill forever. The engine already
            works — the UI lands here next.
          </p>
          <p className="fineprint">
            Engine status:{" "}
            {health === null ? "checking…" : health.api === "ok" ? "online" : "unreachable"}
          </p>
        </section>
      </main>
    </>
  );
}
