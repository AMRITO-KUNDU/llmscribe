export function Architecture() {
  return (
    <section id="architecture" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="font-mono text-xs tracking-widest text-primary uppercase">Architecture</p>
        <h2 className="display mt-3 max-w-2xl text-3xl sm:text-4xl">
          One layer, beneath every agent you run.
        </h2>
        <p className="mt-4 max-w-2xl text-muted">
          Agents stay in the business of deciding. Everything below them — the tree, the search,
          the line ranges, the dependency graph, the diff, the writes, the path checks and the
          secret masking — is one layer they share instead of each reimplementing.
        </p>

        <figure className="mt-10 overflow-hidden rounded-xl border border-border bg-surface p-2 sm:p-3">
          <img
            src="/architecture.svg"
            alt="Diagram: coding agents on top; MCP server, CLI, Python API and desktop app beneath them; all four call one core of fourteen operations; the core reads and writes the local filesystem and Git, with no network access."
            width={1200}
            height={780}
            className="h-auto w-full rounded-lg"
            loading="lazy"
          />
          <figcaption className="px-2 pt-3 pb-1 text-xs text-subtle">
            The source is <code className="font-mono text-muted">docs/public/architecture.svg</code> —
            plain SVG, no build step, so you can fork it.
          </figcaption>
        </figure>

        <div className="mt-10 grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-3">
          {[
            {
              title: "Deterministic by construction",
              body: "Same input, same bytes — on Linux, macOS and Windows. CI runs one fixture on all three and fails on a one-byte difference.",
            },
            {
              title: "Confined by default",
              body: "No absolute paths, no .., no symlinks, nothing outside the project root. Writes are atomic, and a stale revision is refused.",
            },
            {
              title: "Local, and only local",
              body: "No network calls, no account, no telemetry. The layer cannot send your code anywhere, because it has nowhere to send it.",
            },
          ].map((item) => (
            <div key={item.title} className="bg-bg p-6">
              <h3 className="text-base font-medium">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{item.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
