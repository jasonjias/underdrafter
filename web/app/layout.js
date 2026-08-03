import "./globals.css";

export const metadata = {
  title: "UnderDrafter",
  description: "Stateless, bring-your-own-forms PDF filling — map once, fill forever",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
