import { createFileRoute, Link } from "@tanstack/react-router";
import { PageShell } from "@/components/site/page-shell";
import { ARTICLES } from "@/lib/articles";

export const Route = createFileRoute("/writing/")({
  head: () => ({
    meta: [
      { title: "Writing — LLMScribe" },
      {
        name: "description",
        content:
          "Essays on repository infrastructure for AI coding agents: why every harness rebuilds it, and what an agent-facing filesystem layer must refuse to do.",
      },
      { property: "og:title", content: "Writing — LLMScribe" },
      {
        property: "og:description",
        content: "Two essays on the layer between a coding agent and the code it reads.",
      },
    ],
    links: [{ rel: "canonical", href: "https://llmscribe.vercel.app/writing" }],
  }),
  component: WritingIndex,
});

function WritingIndex() {
  return (
    <PageShell
      eyebrow="Writing"
      title="The case for one layer."
      lede={
        <>
          Long-form notes on the problem LLMScribe exists to solve — and the constraints that keep it
          from becoming the thing it replaces.
        </>
      }
    >
      <section className="border-b border-border">
        <div className="mx-auto max-w-3xl px-5 py-16 sm:px-8">
          <ul className="divide-y divide-border">
            {ARTICLES.map((article) => (
              <li key={article.slug} className="py-8 first:pt-0">
                <Link
                  to="/writing/$slug"
                  params={{ slug: article.slug }}
                  className="group block"
                >
                  <div className="flex flex-wrap items-center gap-3 font-mono text-[11px] text-subtle">
                    <time dateTime={article.date}>{article.date}</time>
                    <span aria-hidden>·</span>
                    <span>{article.minutes} min read</span>
                  </div>
                  <h2 className="display mt-2 text-2xl text-fg group-hover:text-primary sm:text-3xl">
                    {article.title}
                  </h2>
                  <p className="mt-2 leading-relaxed text-muted">{article.lede}</p>
                  <span className="mt-3 inline-block font-mono text-xs text-primary underline underline-offset-4 group-hover:no-underline">
                    Read →
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </PageShell>
  );
}
