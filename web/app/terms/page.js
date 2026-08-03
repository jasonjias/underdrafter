import LegalPage from "../../components/LegalPage";

export const metadata = {
  title: "Terms of Service — UnderDrafter",
  description: "The terms that govern use of UnderDrafter.",
};

export default function Terms() {
  return (
    <LegalPage title="Terms of Service" updated="August 2, 2026">
      <p>
        These terms govern your use of UnderDrafter. By creating an account
        or using the service you agree to them. If you are using UnderDrafter
        on behalf of an organization, you represent that you are authorized
        to accept these terms for that organization.
      </p>

      <h2>What UnderDrafter is</h2>
      <p>
        UnderDrafter is software that fills PDF forms: you upload your own
        blank form, create a field map, and the service deterministically
        fills that form from values you provide. Documents are processed
        statelessly — we do not store them.
      </p>

      <h2>What UnderDrafter is not</h2>
      <p>
        UnderDrafter provides no forms, reviews no documents, and gives no
        legal, tax, or other professional advice. No output of the service is
        a substitute for your own judgment; you are responsible for reviewing
        every filled document before you use it.
      </p>

      <h2>Your forms, your licenses</h2>
      <p>
        UnderDrafter works with forms you bring. You are responsible for
        having the right to use, fill, and process any form you upload,
        including any license your form provider requires. We do not grant
        rights to any third-party forms, and we never copy, sell, or
        distribute them — we cannot, because we do not store them.
      </p>

      <h2>Accounts</h2>
      <p>
        Keep your sign-in credentials secure; you are responsible for
        activity under your account. Provide accurate information, and tell
        us promptly if you believe your account has been compromised.
      </p>

      <h2>Plans and billing</h2>
      <p>
        Free and paid tiers are metered on templates, never on pages or
        fills. Paid plans, when available, are billed monthly; you can cancel
        anytime, effective at the end of the current billing period, without
        proration. Prices for new subscriptions may change with notice on the
        pricing page.
      </p>

      <h2>Acceptable use</h2>
      <p>
        Don&rsquo;t use the service to violate the law, to process documents
        you have no right to process, or to attempt to breach or overload the
        service. Uploads are limited to 25MB per file, with per-account
        quotas and rate limits. We may suspend accounts that abuse the
        service.
      </p>

      <h2>Your data</h2>
      <p>
        You retain all rights to your forms, your data, and your maps. You
        grant us only the limited right to process them to provide the
        service, as described in our <a href="/privacy">Privacy Policy</a>.
        Your maps are exportable at every tier.
      </p>

      <h2>Disclaimers</h2>
      <p>
        The service is provided &ldquo;as is.&rdquo; While deterministic
        filling is the point of the product, we do not warrant that the
        service is error-free or uninterrupted, and you must review all
        output before use. To the fullest extent permitted by law, we
        disclaim all implied warranties, including merchantability and
        fitness for a particular purpose.
      </p>

      <h2>Limitation of liability</h2>
      <p>
        To the fullest extent permitted by law, our total liability for any
        claim arising out of the service is limited to the amount you paid us
        in the twelve months before the claim, and we are not liable for
        indirect, incidental, or consequential damages, including lost
        profits.
      </p>

      <h2>Termination</h2>
      <p>
        You may stop using the service and cancel at any time. We may suspend
        or terminate accounts for breach of these terms, with notice where
        practicable. On termination you may export your maps as described in
        the Privacy Policy.
      </p>

      <h2>Governing law</h2>
      <p>
        These terms are governed by the laws of the State of California. Any
        disputes will be resolved in the state or federal courts located in
        California.
      </p>

      <h2>Changes</h2>
      <p>
        We may update these terms as the product evolves; material changes
        will be noted here with an updated date. Continued use after a change
        means you accept the new terms.
      </p>

      <h2>Contact</h2>
      <p>
        Questions: <a href="mailto:jason@zinley.com">jason@zinley.com</a>
      </p>
    </LegalPage>
  );
}
