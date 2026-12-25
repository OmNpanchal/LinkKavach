import './globals.css';

export const metadata = {
  title: 'LinkKavach - Scam Link Checker',
  description: 'Check suspicious links with isolated scanning and risk signals.',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
