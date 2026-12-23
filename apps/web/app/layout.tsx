import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Salsabil — Personal Intelligence",
  description: "A private AI chief of staff for your inbox, opportunities, research, deadlines and projects.",
  applicationName: "Salsabil",
  openGraph: {
    title: "Salsabil — Personal Intelligence",
    description: "A calmer way to stay on top of the things that matter.",
    type: "website",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#102c25",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
