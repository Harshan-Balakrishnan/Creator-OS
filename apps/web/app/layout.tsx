import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Creator OS — Your creative operating system",
  description:
    "Create with your voice, build your brand and manage your content with privacy and human control.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
