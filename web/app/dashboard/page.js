"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useApi } from "../../lib/useApi";

export default function Dashboard() {
  const { apiJson, authReady, userEmail, signOut } = useApi();
  const [me, setMe] = useState(null);
  const [engine, setEngine] = useState("checking…");
  const [billingMsg, setBillingMsg] = useState(null);

  useEffect(() => {
    if (!authReady) return;
    apiJson("/me")
      .then((body) => {
        setMe(body);
        setEngine("online");
      })
      .catch(() => setEngine("unreachable"));
  }, [authReady, apiJson]);

  const goTo = useCallback(
    async (path, payload) => {
      setBillingMsg(null);
      try {
        const r = await apiJson(path, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload ?? {}),
        });
        if (r.url) window.location.href = r.url;
      } catch {
        setBillingMsg("Billing isn't configured in this environment yet.");
      }
    },
    [apiJson]
  );

  const limits = me?.limits ?? {};
  const usage = me?.usage ?? {};
  const cap = (n) => (n === null || n === undefined ? "unlimited" : n);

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
          <p className="fineprint">Engine status: {engine}</p>
        </section>

        {me ? (
          <section className="section">
            <h2>Plan</h2>
            <p className="sectionlede">
              You&apos;re on the <strong>{me.tier}</strong> tier —{" "}
              {usage.templates ?? 0}/{cap(limits.templates)} templates,{" "}
              {usage.fills_this_month ?? 0}/{cap(limits.fills_per_month)} fills
              this month.
            </p>
            {me.tier === "free" ? (
              <p>
                <button className="cta" onClick={() => goTo("/billing/checkout", { tier: "solo" })}>
                  Upgrade to Solo — $20/mo
                </button>{" "}
                <button className="cta" onClick={() => goTo("/billing/checkout", { tier: "pro" })}>
                  Upgrade to Pro — $49/mo
                </button>
              </p>
            ) : (
              <p>
                <button className="cta" onClick={() => goTo("/billing/portal")}>
                  Manage billing
                </button>
              </p>
            )}
            {billingMsg ? <p className="fineprint">{billingMsg}</p> : null}
          </section>
        ) : null}
      </main>
    </>
  );
}
