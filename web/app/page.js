import Link from "next/link";

export const metadata = {
  title: "UnderDrafter",
  description:
    "Stateless, bring-your-own-forms PDF filling. Map once, fill forever — we never store your documents.",
};

const DIFFERENTIATORS = [
  {
    title: "We don't store your documents",
    body: "Literally true. Fills process in memory and the filled PDF comes back in the response — purged in seconds. Your maps and account are the only thing we keep.",
  },
  {
    title: "Portable maps",
    body: "Your field maps are plain JSON you can export and import at every tier, free. No lock-in: the work you put into mapping a form is always yours.",
  },
  {
    title: "Hash-pinned fills",
    body: "Every map is pinned to the exact revision of the form it was built on. If the form doesn't match, the fill refuses to run — no silent wrong-revision fills.",
  },
  {
    title: "One map, fill and sign",
    body: "The same map that fills your form places your DocuSign signature and initial tabs. Map once; both jobs are done.",
  },
  {
    title: "Fill receipts",
    body: "Every fill returns a receipt: form hash verified, map version, fields filled, processing time, purge confirmation. Proof, not promises.",
  },
  {
    title: "Deterministic, no AI",
    body: "Same data in, same PDF out, every single time. Nothing on your documents is ever left to a model's best guess.",
  },
];

export default function Landing() {
  return (
    <>
      <nav className="sitenav">
        <span className="brand">UnderDrafter</span>
        <span className="spacer" />
        <a href="#features">Features</a>
        <a href="#pricing">Pricing</a>
        <a href="#contact">Contact</a>
        <Link href="/dashboard" className="cta small">
          Open dashboard
        </Link>
      </nav>

      <main className="site">
        <section className="hero">
          <h1>UnderDrafter</h1>
          <p className="tagline">
            Stateless, bring-your-own-forms PDF filling. Upload your form,
            map its fields once, then fill it perfectly forever — from the
            dashboard or the API. We never see, store, or ship your forms.
          </p>
          <Link href="/dashboard" className="cta">
            Open dashboard →
          </Link>
        </section>

        <section className="section">
          <h2>Map once, fill forever</h2>
          <div className="grid">
            <div className="feature">
              <h3>1 · Bring</h3>
              <p>Your blank forms stay yours. Upload one; blanks and checkboxes are auto-detected in seconds.</p>
            </div>
            <div className="feature">
              <h3>2 · Map</h3>
              <p>Review and name the detected fields, then freeze a versioned JSON map pinned to the form's content hash.</p>
            </div>
            <div className="feature">
              <h3>3 · Fill</h3>
              <p>Every fill after that is deterministic: send field values, get back the filled PDF and a receipt. Nothing retained.</p>
            </div>
          </div>
        </section>

        <section id="features" className="section">
          <h2>Why UnderDrafter</h2>
          <div className="grid">
            {DIFFERENTIATORS.map((f) => (
              <div className="feature" key={f.title}>
                <h3>{f.title}</h3>
                <p>{f.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="pricing" className="section">
          <h2>Pricing</h2>
          <p className="sectionlede">
            Metered on templates — never on pages or fills.
          </p>
          <div className="grid tiers">
            <div className="tier">
              <h3>Free</h3>
              <div className="price">$0</div>
              <p>1 template, ~25 fills a month, proof sheets, full map export. Enough to know it works.</p>
            </div>
            <div className="tier">
              <h3>Solo</h3>
              <div className="price">$20<span>/mo</span></div>
              <p>10 templates, ~1,000 fills a month, DocuSign handoff. For one person who fills the same forms all day.</p>
            </div>
            <div className="tier">
              <h3>Pro</h3>
              <div className="price">$49<span>/mo</span></div>
              <p>Unlimited templates, batch fill from CSV/JSON, API key. For teams and integrations.</p>
            </div>
          </div>
          <p className="fineprint">
            Billing is coming online — sign in to start on the Free tier today.
          </p>
        </section>

        <section id="contact" className="section">
          <h2>Contact</h2>
          <p className="contactline">
            Questions, or a form the detector should handle better?
          </p>
          <a className="cta" href="mailto:jason@zinley.com">
            Email us
          </a>
        </section>
      </main>

      <footer className="sitefoot">
        <div className="footrow">
          <span>© 2026 UnderDrafter</span>
          <span className="spacer" />
          <span>Your documents are never stored.</span>
          <Link href="/privacy">Privacy</Link>
          <Link href="/terms">Terms</Link>
        </div>
        <div className="footnote">
          UnderDrafter fills forms you are licensed to use; it provides no
          forms, reviews no documents, and gives no legal or professional
          advice.
        </div>
      </footer>
    </>
  );
}
