import LegalPage from "../../components/LegalPage";

export const metadata = {
  title: "Privacy Policy — UnderDrafter",
  description: "How UnderDrafter handles your data.",
};

export default function Privacy() {
  return (
    <LegalPage title="Privacy Policy" updated="August 2, 2026">
      <p>
        UnderDrafter (&ldquo;we,&rdquo; &ldquo;us&rdquo;) provides stateless
        PDF form-filling software. This policy describes what information we
        handle, why, and the choices you have. The short version: we keep
        your field maps and account details, we process your documents in
        memory without storing them, and we never sell data or use it to
        train AI models.
      </p>

      <h2>What we store</h2>
      <p>
        <strong>Account information.</strong> When you sign in with Google,
        we receive your name and email address. We use these to operate your
        account and contact you about the service.
      </p>
      <p>
        <strong>Field maps.</strong> The JSON maps you create (field names,
        positions, form content hashes) are stored so your templates work
        across sessions. Maps never contain filled values.
      </p>

      <h2>What we never store</h2>
      <p>
        <strong>Your documents.</strong> Blank forms and fill data are
        processed entirely in memory: the filled PDF is returned in the
        response and purged within seconds. We do not retain your forms, the
        values you fill into them, or the completed documents — and our
        error tracking and logs never capture request bodies.
      </p>

      <h2>Technical logs</h2>
      <p>
        We keep basic server logs (timestamps, request paths, status codes,
        error types) to keep the service reliable and secure. Log entries
        never include document contents or fill values.
      </p>

      <h2>Service providers</h2>
      <p>We share data with a small number of providers, only as needed:</p>
      <ul>
        <li>
          <strong>Supabase</strong> — authentication (your Google account
          email and account status).
        </li>
        <li>
          <strong>DocuSign</strong> — only if you connect your own DocuSign
          account and send a document for signature; the envelope is created
          under your account, not ours.
        </li>
        <li>
          <strong>Vercel and Cloudflare</strong> — website hosting and
          network routing.
        </li>
      </ul>
      <p>We do not sell personal information to anyone.</p>

      <h2>Cookies</h2>
      <p>
        We use only the cookies required to keep you signed in. No
        advertising or cross-site tracking cookies.
      </p>

      <h2>Retention and deletion</h2>
      <p>
        Account details and maps are kept while your account is active.
        Email us to request export or deletion and we will honor it within
        30 days, except where retention is required for legal or billing
        records. Documents are not retained at all, so there is nothing to
        delete.
      </p>

      <h2>Changes</h2>
      <p>
        If this policy changes materially, we will note it here and update
        the date above.
      </p>

      <h2>Contact</h2>
      <p>
        Questions or requests:{" "}
        <a href="mailto:jason@zinley.com">jason@zinley.com</a>
      </p>
    </LegalPage>
  );
}
