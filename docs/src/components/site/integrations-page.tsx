import { CopyButton } from "@/components/site/copy-button";
import { SITE } from "@/lib/site";

const TOOL_LOOP = `from llmscribe import Repository, tool_schemas

repo = Repository(".")            # the one path an agent can reach
tools = tool_schemas("anthropic") # 14 schemas, ~2.9k tokens
handlers = repo.handlers()        # name -> callable, same JSON as the CLI

# inside your agent loop
result = handlers["search"](query="process_payment")
print(result["data"]["matches"])`;

const LANGCHAIN = `from llmscribe import Repository
from llmscribe.adapters import as_langchain_tools

agent = create_react_agent(model, as_langchain_tools(Repository(".")))`;

const PYDANTIC = `from llmscribe import Repository
from llmscribe.adapters import as_pydantic_ai_tools

agent = Agent("openai:gpt-5", tools=as_pydantic_ai_tools(Repository(".")))`;

const CI = `- name: What does this pull request touch?
  run: |
    pip install llmscribe
    python examples/pr_review.py --commit "\${{ github.event.pull_request.base.sha }}"`;

const CLI_PIPE = `# every command takes --json, so it composes with jq
llmscribe dependencies src/api/orders.py --json --path . \\
  | jq -r '.data.used_by[]'`;

const EXAMPLES = [
  {
    name: "examples/pr_review.py",
    what: "Lists the changed files, then the files that import each one — the places a reviewer forgets to look.",
    run: "python examples/pr_review.py --commit HEAD~1",
  },
  {
    name: "examples/rag_ingest.py",
    what: "Chunks a repository into JSONL with the file path kept as metadata. LLMScribe does not embed; this gets your code into the shape an embedding pipeline wants.",
    run: "python examples/rag_ingest.py path/to/project > chunks.jsonl",
  },
  {
    name: "examples/repo_report.py",
    what: "File and directory counts plus the most-imported modules — the centre of gravity of an unfamiliar codebase.",
    run: "python examples/repo_report.py path/to/project",
  },
];

export function IntegrationsPage() {
  return (
    <>
      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">Three ways to put it behind an agent</h2>
          <div className="mt-8 grid gap-6 lg:grid-cols-3">
            <article className="overflow-hidden rounded-xl border border-border bg-surface">
              <header className="border-b border-border px-5 py-4">
                <p className="font-mono text-xs text-primary">MCP</p>
                <h3 className="mt-1 text-base font-medium">Any MCP client</h3>
                <p className="mt-1 text-sm text-muted">
                  One command in the client you already use. No code.
                </p>
              </header>
              <div className="px-5 py-4">
                <code className="block font-mono text-xs text-fg/90">
                  claude mcp add llmscribe -- llmscribe-mcp
                </code>
                <a
                  href="/#connect"
                  className="mt-3 inline-block font-mono text-xs text-primary underline underline-offset-4 hover:no-underline"
                >
                  13 clients, exact config →
                </a>
              </div>
            </article>

            <article className="overflow-hidden rounded-xl border border-border bg-surface">
              <header className="border-b border-border px-5 py-4">
                <p className="font-mono text-xs text-primary">Python</p>
                <h3 className="mt-1 text-base font-medium">Your own loop</h3>
                <p className="mt-1 text-sm text-muted">
                  Schemas for the model, handlers for you, one envelope out.
                </p>
              </header>
              <div className="px-5 py-4">
                <pre className="overflow-x-auto font-mono text-xs leading-relaxed text-fg/90">
                  {`from llmscribe import Repository
repo = Repository(".")
repo.handlers()["search"](query="auth")`}
                </pre>
              </div>
            </article>

            <article className="overflow-hidden rounded-xl border border-border bg-surface">
              <header className="border-b border-border px-5 py-4">
                <p className="font-mono text-xs text-primary">CLI</p>
                <h3 className="mt-1 text-base font-medium">Scripts and CI</h3>
                <p className="mt-1 text-sm text-muted">
                  Fourteen commands, every one with <code className="font-mono">--json</code>.
                </p>
              </header>
              <div className="px-5 py-4">
                <pre className="overflow-x-auto font-mono text-xs leading-relaxed text-fg/90">
                  {CLI_PIPE}
                </pre>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">Working code, not a diagram</h2>
          <p className="mt-3 max-w-2xl text-muted">
            Every block below runs against the published package. The framework adapters import
            their framework lazily, so installing LLMScribe never drags one in.
          </p>

          <div className="mt-8 grid gap-6 lg:grid-cols-2">
            {[
              { title: "A tool loop you own", code: TOOL_LOOP, lang: "python" },
              { title: "LangChain", code: LANGCHAIN, lang: "python" },
              { title: "PydanticAI", code: PYDANTIC, lang: "python" },
              { title: "GitHub Actions", code: CI, lang: "yaml" },
            ].map((block) => (
              <div
                key={block.title}
                className="overflow-hidden rounded-xl border border-border bg-surface"
              >
                <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
                  <span className="font-mono text-xs text-fg/90">{block.title}</span>
                  <CopyButton text={block.code} />
                </div>
                <pre className="overflow-x-auto px-4 py-3 font-mono text-xs leading-relaxed text-fg/90">
                  {block.code}
                </pre>
              </div>
            ))}
          </div>

          <p className="mt-6 text-sm text-muted">
            LlamaIndex and smolagents work the same way —{" "}
            <code className="font-mono text-fg/90">as_llamaindex_tools()</code>,{" "}
            <code className="font-mono text-fg/90">as_smolagents_tools()</code>. All five adapters
            are listed in the{" "}
            <a
              className="text-primary underline underline-offset-4 hover:no-underline"
              href={SITE.github}
            >
              README
            </a>
            .
          </p>
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">Three scripts in the repo</h2>
          <div className="mt-8 overflow-hidden rounded-xl border border-border">
            {EXAMPLES.map((item, i) => (
              <div
                key={item.name}
                className={
                  "grid gap-2 p-5 sm:grid-cols-[minmax(0,0.9fr)_minmax(0,1.4fr)] sm:gap-8 " +
                  (i % 2 === 1 ? "bg-surface" : "bg-bg")
                }
              >
                <div>
                  <p className="font-mono text-sm text-primary">{item.name}</p>
                  <p className="mt-1 font-mono text-[11px] text-subtle">{item.run}</p>
                </div>
                <p className="text-sm leading-relaxed text-muted">{item.what}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
