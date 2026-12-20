import { createFileRoute } from "@tanstack/react-router";
import { ComparePage } from "@/components/site/compare-page";
import { PageShell } from "@/components/site/page-shell";

export const Route = createFileRoute("/compare")({
  head: () => ({
    meta: [
      { title: "Compare — LLMScribe vs building it yourself" },
      {
        name: "description",
        content:
          "What it takes to give a coding agent repository access yourself — containment, encodings, truncation, atomic writes, cross-platform output — and what LLMScribe does instead.",
      },
      { property: "og:title", content: "Compare — LLMScribe vs building it yourself" },
      {
        property: "og:description",
        content:
          "Fifteen rows of work between your agent and your code, plus the six things LLMScribe refuses to do on purpose.",
      },
    ],
    links: [{ rel: "canonical", href: "https://llmscribe.vercel.app/compare" }],
  }),
  component: CompareRoute,
});

function CompareRoute() {
  return (
    <PageShell
      eyebrow="Compare"
      title="Do you want to build this yourself?"
      lede={
        <>
          You can. The happy path takes a weekend. This page is the honest accounting of what comes
          after it — and where a shell, the official filesystem server or a packer is the better
          answer.
        </>
      }
    >
      <ComparePage />
    </PageShell>
  );
}
