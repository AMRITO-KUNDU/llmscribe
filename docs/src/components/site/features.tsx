import { AppWindow, FileCode2, FolderX, Bot, GitBranch, ShieldCheck } from "lucide-react";
import { EXTENSIONS, IGNORED } from "@/lib/site";

const FEATURES = [
  {
    icon: Bot,
    title: "One server, fourteen tools",
    body: "Built-in Model Context Protocol server with 14 tools for reading and changing a project. Every tool carries MCP annotations, so a client can auto-approve reads and warn before a delete.",
  },
  {
    icon: GitBranch,
    title: "See the change before you ship it",
    body: "Inspect modified files and unified diffs via the project_diff tool, supporting staged, unstaged and specific commit comparisons.",
  },
  {
    icon: AppWindow,
    title: "Three ways in, one answer out",
    body: "An MCP server for agents, a CLI for terminal power users, and a Python API for your own programs. One core, so a script and an agent see identical output.",
  },
  {
    icon: FolderX,
    title: "It already knows what to skip",
    body: "Drops .git, node_modules, venv, build caches, IDE folders, OS junk, and anything listed in the project's own .gitignore.",
  },
  {
    icon: ShieldCheck,
    title: "Nothing is cut without saying so",
    body: "Enforces 50-file batch caps, 400k character content limits, 200k diff character caps, and 20 closed, documented error codes.",
  },
  {
    icon: ShieldCheck,
    title: "Secrets are masked before they leave",
    body: "AWS, GitHub, Slack, Stripe, Google and OpenAI keys, JWTs, bearer headers, connection strings and private keys become [REDACTED:kind] before a model sees them. Add your own token shapes with redact_extra.",
  },
  {
    icon: FileCode2,
    title: "A library, not just a server",
    body: "from llmscribe import Repository — one object for map, search, read, dependencies, diff and every write, returning the same dataclasses the CLI and MCP server use.",
  },
];

export function Features() {
  return (
    <section id="features" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="font-mono text-xs tracking-widest text-primary uppercase">Capabilities</p>
        <h2 className="display mt-3 max-w-xl text-3xl sm:text-4xl">
          Nothing here is inferred.
        </h2>

        <div className="mt-12 grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <article key={f.title} className="bg-bg p-6 sm:p-7">
              <f.icon className="size-5 text-primary" strokeWidth={1.6} />
              <h3 className="mt-4 text-base font-medium">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{f.body}</p>
            </article>
          ))}
        </div>

        <div className="mt-12 grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-border bg-surface p-6 sm:p-8">
            <h3 className="text-base font-medium">Supported Text Files</h3>
            <p className="mt-1 text-sm text-muted">
              Common source code, configuration, scripts, and text extensions.
            </p>
            <ul className="mt-5 flex flex-wrap gap-2">
              {EXTENSIONS.map((ext) => (
                <li
                  key={ext}
                  className="rounded-full border border-border bg-bg px-3 py-1 font-mono text-xs text-fg"
                >
                  {ext}
                </li>
              ))}
              <li className="rounded-full border border-border px-3 py-1 font-mono text-xs text-muted">
                + many more
              </li>
            </ul>
          </div>
          <div className="rounded-xl border border-border bg-surface p-6 sm:p-8">
            <h3 className="text-base font-medium">Ignored Automatically</h3>
            <p className="mt-1 text-sm text-muted">
              Dependencies, build outputs, IDE config, binary assets, and your .gitignore.
            </p>
            <ul className="mt-5 flex flex-wrap gap-2">
              {IGNORED.map((item) => (
                <li
                  key={item}
                  className="rounded-full border border-border bg-bg px-3 py-1 font-mono text-xs text-muted"
                >
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
