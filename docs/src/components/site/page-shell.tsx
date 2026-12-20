import type { ReactNode } from "react";
import { FinalCta, Footer } from "@/components/site/footer";
import { Header } from "@/components/site/header";

export function PageShell({
  eyebrow,
  title,
  lede,
  children,
}: {
  eyebrow: string;
  title: string;
  lede: ReactNode;
  children: ReactNode;
}) {
  return (
    <div id="top" className="min-h-dvh">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-primary-foreground"
      >
        Skip to content
      </a>
      <Header />
      <main id="main">
        <section className="paper-wash border-b border-border">
          <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
            <p className="font-mono text-xs tracking-widest text-primary uppercase">{eyebrow}</p>
            <h1 className="display mt-4 max-w-3xl text-4xl sm:text-5xl">{title}</h1>
            <p className="mt-5 max-w-2xl leading-relaxed text-muted">{lede}</p>
          </div>
        </section>
        {children}
        <FinalCta />
      </main>
      <Footer />
    </div>
  );
}
