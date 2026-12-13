const STEPS = [
  {
    n: "01",
    title: "Point it at a project",
    body: "One path, in the MCP server, the CLI or Repository() in Python. Everything the agent can reach is inside that directory, and nothing outside it is reachable at all.",
  },
  {
    n: "02",
    title: "The agent asks, the layer answers",
    body: "Map, search, read with line ranges, the dependency graph, the git diff, and seven write operations. Every call returns the same envelope: data, metadata, and what was cut.",
  },
  {
    n: "03",
    title: "The same JSON on every OS",
    body: "No shell to parse, no per-platform quirks. CI runs one fixture on Ubuntu, macOS and Windows and fails if the output differs by a byte.",
  },
];

export function HowItWorks() {
  return (
    <section id="how" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="font-mono text-xs tracking-widest text-primary uppercase">How it works</p>
        <h2 className="display mt-3 max-w-xl text-3xl sm:text-4xl">
          One interface. Every operating system.
        </h2>

        <ol className="mt-12 grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-3">
          {STEPS.map((step) => (
            <li key={step.n} className="bg-bg p-6 sm:p-8">
              <p className="font-mono text-xs text-primary">{step.n}</p>
              <h3 className="mt-4 text-lg font-medium">{step.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{step.body}</p>
            </li>
          ))}
        </ol>

        <blockquote className="mt-14 max-w-2xl">
          <p className="display text-2xl italic text-fg sm:text-3xl">
            An agent should not have to know which operating system it is on to read a file.
          </p>
        </blockquote>
      </div>
    </section>
  );
}
