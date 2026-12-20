import { createFileRoute } from "@tanstack/react-router";
import { PageShell } from "@/components/site/page-shell";
import { Playground } from "@/components/site/playground";

export const Route = createFileRoute("/playground")({
  head: () => ({
    meta: [
      { title: "Playground — LLMScribe" },
      {
        name: "description",
        content:
          "Click through all fourteen LLMScribe tools and see the exact response each one returns, recorded from a real run on a fixture project.",
      },
      { property: "og:title", content: "Playground — LLMScribe" },
      {
        property: "og:description",
        content:
          "Fourteen tools, real recorded output. Map, search, read, dependencies, diff and seven write operations.",
      },
    ],
    links: [{ rel: "canonical", href: "https://llmscribe.vercel.app/playground" }],
  }),
  component: PlaygroundPage,
});

function PlaygroundPage() {
  return (
    <PageShell
      eyebrow="Playground"
      title="Fourteen tools. Real output."
      lede={
        <>
          Pick a tool, press Run, and watch the response arrive. Every line is a recording from the
          installed CLI against a small fixture project — not a mockup, and not a live sandbox, since
          this page is static. Switch between markdown and JSON to see the same data in both shapes.
        </>
      }
    >
      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-14 sm:px-8 sm:py-16">
          <Playground />
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-14 sm:px-8 sm:py-16">
          <h2 className="display text-2xl sm:text-3xl">Run it for real</h2>
          <p className="mt-3 max-w-2xl text-muted">
            The playground is a recording. The same calls against your own project take one install:
          </p>
          <pre className="mt-6 overflow-x-auto rounded-xl border border-border bg-surface px-5 py-4 font-mono text-sm leading-relaxed text-fg/90">
            {`pip install llmscribe
llmscribe search "process_payment" --path .
llmscribe dependencies src/api/orders.py --path . --json`}
          </pre>
          <p className="mt-4 max-w-2xl text-sm text-muted">
            For an agent, skip the CLI and add the server:{" "}
            <code className="font-mono text-fg/90">claude mcp add llmscribe -- llmscribe-mcp</code>.
            Every write tool shown here is atomic, path-confined and reports exactly what changed.
          </p>
        </div>
      </section>
    </PageShell>
  );
}
