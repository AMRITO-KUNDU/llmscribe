import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { PageShell } from "@/components/site/page-shell";
import { ARTICLES, articleBySlug } from "@/lib/articles";

export const Route = createFileRoute("/writing/$slug")({
  loader: ({ params }) => {
    const article = articleBySlug(params.slug);
    if (!article) throw notFound();
    return { title: article.title, lede: article.lede, slug: article.slug };
  },
  head: ({ loaderData }) => {
    const title = loaderData ? `${loaderData.title} — LLMScribe` : "Writing — LLMScribe";
    return {
      meta: [
        { title },
        { name: "description", content: loaderData?.lede ?? "Writing from LLMScribe." },
        { property: "og:title", content: title },
        { property: "og:description", content: loaderData?.lede ?? "" },
        { property: "og:type", content: "article" },
      ],
      links: [
        {
          rel: "canonical",
          href: `https://llmscribe.vercel.app/writing/${loaderData?.slug ?? ""}`,
        },
      ],
    };
  },
  component: ArticlePage,
  notFoundComponent: Missing,
});

function ArticlePage() {
  const { slug } = Route.useParams();
  const article = articleBySlug(slug);
  if (!article) return <Missing />;
  const index = ARTICLES.findIndex((item) => item.slug === slug);
  const next = ARTICLES[index + 1];

  return (
    <PageShell
      eyebrow={`${article.date} · ${article.minutes} min read`}
      title={article.title}
      lede={article.lede}
    >
      <article className="border-b border-border">
        <div className="mx-auto max-w-3xl px-5 py-14 sm:px-8 sm:py-16">
          <div className="prose-llmscribe space-y-5 text-[15px] leading-relaxed text-muted [&_code]:rounded [&_code]:bg-elevated [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:font-mono [&_code]:text-[13px] [&_code]:text-fg [&_h2]:mt-10 [&_h2]:font-sans [&_h2]:text-xl [&_h2]:font-medium [&_h2]:text-fg [&_li]:pl-1 [&_p]:text-muted [&_pre]:overflow-x-auto [&_pre]:rounded-xl [&_pre]:border [&_pre]:border-border [&_pre]:bg-surface [&_pre]:px-5 [&_pre]:py-4 [&_pre]:font-mono [&_pre]:text-xs [&_pre]:leading-relaxed [&_pre]:text-fg/90 [&_strong]:font-medium [&_strong]:text-fg [&_ul]:list-disc [&_ul]:space-y-2 [&_ul]:pl-5">
            {article.body}
          </div>

          <div className="mt-12 flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6">
            <Link to="/writing" className="font-mono text-xs text-primary underline underline-offset-4 hover:no-underline">
              ← All writing
            </Link>
            {next ? (
              <Link
                to="/writing/$slug"
                params={{ slug: next.slug }}
                className="max-w-sm text-right font-mono text-xs text-muted hover:text-fg"
              >
                Next: {next.title} →
              </Link>
            ) : null}
          </div>
        </div>
      </article>
    </PageShell>
  );
}

function Missing() {
  return (
    <PageShell
      eyebrow="Not found"
      title="That article does not exist."
      lede={
        <>
          It may have been renamed.{" "}
          <Link to="/writing" className="text-primary underline underline-offset-4">
            See all writing
          </Link>
          .
        </>
      }
    >
      <div className="mx-auto max-w-3xl px-5 py-16 sm:px-8" />
    </PageShell>
  );
}
