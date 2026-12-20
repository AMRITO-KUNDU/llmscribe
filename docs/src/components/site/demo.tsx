import { SITE } from "@/lib/site";

export function Demo() {
  return (
    <section id="demo" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div>
            <p className="font-mono text-xs tracking-widest text-primary uppercase">Demo</p>
            <h2 className="display mt-3 max-w-xl text-3xl sm:text-4xl">
              Sixty seconds of the real command.
            </h2>
            <p className="mt-4 max-w-xl text-muted">
              No cuts, no mockups. The video is a scripted run of the installed CLI against a small
              project — the output you see is the output the tool printed.
            </p>
          </div>
          <a
            href="/playground"
            className="font-mono text-sm text-primary underline underline-offset-4 hover:no-underline"
          >
            Or try the tools yourself →
          </a>
        </div>

        <div className="mt-10 overflow-hidden rounded-xl border border-border bg-surface p-2 sm:p-3">
          <video
            className="h-auto w-full rounded-lg"
            poster="/demo-poster.png"
            controls
            muted
            playsInline
            preload="none"
            width={1280}
            height={720}
          >
            <source src="/demo.mp4" type="video/mp4" />
            Your browser cannot play this video. The commands are in the{" "}
            <a className="underline" href={SITE.github}>
              repository
            </a>
            .
          </video>
          <div className="flex flex-wrap items-center justify-between gap-2 px-2 pt-3 pb-1">
            <p className="text-xs text-subtle">
              Rendered by <code className="font-mono text-muted">scripts/build_demo_assets.py</code>{" "}
              from real CLI output — rerun it and you get the same frames.
            </p>
            <p className="font-mono text-[11px] text-subtle">62s · 1280×720 · no audio</p>
          </div>
        </div>
      </div>
    </section>
  );
}
