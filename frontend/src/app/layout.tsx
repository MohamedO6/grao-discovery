import type { Metadata } from "next";
import {
  Public_Sans,
  Barlow_Condensed,
  JetBrains_Mono,
} from "next/font/google";
import "./globals.css";
const sans = Public_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
});
const display = Barlow_Condensed({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-display",
});
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });
export const metadata: Metadata = {
  title: "GRAO Discovery | Industrial Control Center",
  description:
    "Evidence-led industrial scheduling with independent runtime verification.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={`${sans.variable} ${display.variable} ${mono.variable}`}>
        {children}
      </body>
    </html>
  );
}
