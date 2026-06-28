import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import backgroundImage from "../../assets/beautiful-background.png";
import "./globals.css";

export const metadata: Metadata = {
  title: "Toy-LWE Questline",
  description: "Agent-assisted Toy-LWE cryptanalysis testbed",
};

const navigationItems = [
  { href: "/", label: "Chat" },
  { href: "/dashboard", label: "Lab" },
] as const;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div
          className="min-h-screen bg-cover bg-center bg-fixed"
          style={{ backgroundImage: `url(${backgroundImage.src})` }}
        >
          <div className="min-h-screen bg-[rgba(255,236,244,0.30)]">
            <header className="px-4 py-4 sm:px-6">
              <nav className="app-glass mx-auto flex max-w-6xl items-center justify-between rounded-[8px] px-4 py-3">
                <Link href="/" className="flex items-center gap-3">
                  <span className="grid h-9 w-9 place-items-center rounded-[6px] bg-[#2b1635] text-sm font-black text-[#f7c948] shadow-[inset_0_-3px_0_rgba(255,255,255,0.18)]">
                    LW
                  </span>
                  <span className="font-display text-sm font-black uppercase text-[#2b1635] sm:text-base">
                    Toy-LWE Questline
                  </span>
                </Link>
                <div className="flex items-center gap-2">
                  {navigationItems.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      className="rounded-[6px] border border-[#2b1635]/15 bg-white/55 px-3 py-2 text-xs font-bold uppercase text-[#4e244c] transition hover:border-[#b83272]/40 hover:bg-white/80"
                    >
                      {item.label}
                    </Link>
                  ))}
                </div>
              </nav>
            </header>
            <main className="mx-auto max-w-6xl px-4 pb-8 sm:px-6">{children}</main>
          </div>
        </div>
      </body>
    </html>
  );
}
