import Link from "next/link";

export default function LegalPage({ title, updated, children }) {
  return (
    <>
      <nav className="sitenav">
        <Link href="/" className="brand" style={{ textDecoration: "none", color: "inherit" }}>
          UnderDrafter
        </Link>
        <span className="spacer" />
        <Link href="/">Home</Link>
        <Link href="/privacy">Privacy</Link>
        <Link href="/terms">Terms</Link>
      </nav>

      <main className="site">
        <section className="section legal">
          <h1>{title}</h1>
          <p className="legalmeta">Last updated: {updated}</p>
          {children}
        </section>
      </main>

      <footer className="sitefoot">
        <div className="footrow">
          <span>© 2026 UnderDrafter</span>
          <span className="spacer" />
          <Link href="/privacy">Privacy</Link>
          <Link href="/terms">Terms</Link>
        </div>
      </footer>
    </>
  );
}
