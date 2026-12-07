import type { Metadata } from "next";

import "./globals.css";
import "./experience.css";

export const metadata: Metadata = {
  title: {
    default: "Creator OS — Make room for your ideas",
    template: "%s · Creator OS",
  },
  description:
    "A voice-first, privacy-focused creative operating system for people, creators and businesses. Shape ideas into content while keeping control.",
  applicationName: "Creator OS",
  keywords: [
    "Creator OS",
    "AI content creation",
    "voice-first content",
    "creator workspace",
    "privacy-first AI",
    "Sinhala content",
    "Tamil content",
  ],
  authors: [{ name: "Harshan Balakrishnan" }],
  creator: "Harshan Balakrishnan",
  openGraph: {
    title: "Creator OS — Make room for your ideas",
    description:
      "Your voice, your knowledge, your brand — turned into thoughtful content.",
    siteName: "Creator OS",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Creator OS — Make room for your ideas",
    description:
      "A voice-first, privacy-focused creative operating system.",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
