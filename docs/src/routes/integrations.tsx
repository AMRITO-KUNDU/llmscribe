import { createFileRoute } from "@tanstack/react-router";
import { IntegrationsPage } from "@/components/site/integrations-page";
import { PageShell } from "@/components/site/page-shell";

export const Route = createFileRoute("/integrations")({
  head: () => ({
    meta: [
      { title: "Integrations — LLMScribe" },
      {
        name: "description",
        content:
          "Put LLMScribe behind your agent: an MCP server for any client, a Python tool loop, framework adapters for LangChain, LlamaIndex, PydanticAI and smolagents, or the CLI in CI.",
      },
      { property: "og:title", content: "Integrations — LLMScribe" },
      {
        property: "og:description",
        content:
          "Working code for MCP clients, Python agents, five framework adapters and GitHub Actions.",
      },
    ],
    links: [{ rel: "canonical", href: "https://llmscribe.vercel.app/integrations" }],
  }),
  component: IntegrationsRoute,
});

function IntegrationsRoute() {
  return (
    <PageShell
      eyebrow="Integrations"
      title="One layer, whatever is driving it."
      lede={
        <>
          The same fourteen operations reach your agent through four surfaces: an MCP server, a
          Python API, a CLI and a desktop app. Below are the code paths people actually use, copied
          from the repository rather than invented for a landing page.
        </>
      }
    >
      <IntegrationsPage />
    </PageShell>
  );
}
