const ROWS: { need: string; yours: string; ours: string }[] = [
  {
    need: "Directory tree, contents excluded",
    yours: "os.walk plus your own ignore rules",
    ours: "project_map, with depth and sizes",
  },
  {
    need: ".gitignore semantics that match git",
    yours: "pathspec wired by hand — nested files, negation, directory rules",
    ours: "built in, real pathspec semantics",
  },
  {
    need: "Literal search with line numbers",
    yours: "shell out to grep, then parse its text",
    ours: "search returns path, line, matched text, match type",
  },
  {
    need: "Read part of a large file",
    yours: "readlines plus encoding guesswork",
    ours: "read with start_line and end_line",
  },
  {
    need: "Read several files in one call",
    yours: "your own partial-failure handling",
    ours: "read_many, 50-file cap, per-file errors",
  },
  {
    need: "Import graph, both directions",
    yours: "one parser per language, kept in sync",
    ours: "project_dependencies, six languages, plus used_by",
  },
  {
    need: "Git status and a unified diff",
    yours: "subprocess, quoting, timeouts, exit codes",
    ours: "project_diff, staged, unstaged or per-commit",
  },
  {
    need: "Path containment",
    yours: "the traversal bug you ship in month three",
    ours: "absolute paths, .., NUL bytes and symlinks refused on every call",
  },
  {
    need: "Writes that cannot corrupt a file",
    yours: "temp file, fsync, rename, and the stale-revision check",
    ours: "atomic writes; expect_revision refuses a file that moved on",
  },
  {
    need: "Encoding round-trip",
    yours: "detect cp1252, UTF-8 BOM, UTF-16, and re-encode correctly",
    ours: "detected and preserved on write",
  },
  {
    need: "Secrets masked before the model sees them",
    yours: "a regex list you maintain forever",
    ours: "on by default on every surface, plus your own shapes",
  },
  {
    need: "Truncation that is never silent",
    yours: "usually forgotten until an agent reasons from half a file",
    ours: "truncated, truncation_note, omitted_files on every cut",
  },
  {
    need: "Identical bytes on Linux, macOS and Windows",
    yours: "three code paths and a bug report from a Windows user",
    ours: "one fixture, three runners in CI, byte-for-byte comparison",
  },
  {
    need: "Tool schemas an agent can read",
    yours: "hand-written JSON Schema that drifts from the code",
    ours: "schema.py generates OpenAI, Anthropic and MCP shapes",
  },
  {
    need: "Errors a caller can branch on",
    yours: "your own exception classes",
    ours: "20 stable error codes, documented",
  },
];

const AGAINST_SHELL = [
  { need: "List a directory", linux: "ls -la", win: "dir /a", ours: "map" },
  { need: "Find files by name", linux: "find . -name '*.py'", win: "Get-ChildItem -Recurse -Filter *.py", ours: "search" },
  { need: "Search inside files", linux: "grep -rn 'auth' .", win: "Select-String -Pattern auth", ours: "search" },
  { need: "Read a file", linux: "cat app.py", win: "type app.py", ours: "read" },
  { need: "Compare versions", linux: "diff -ru old new", win: "fc /r (not recursive)", ours: "diff" },
];

export function ComparePage() {
  return (
    <>
      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">
            What you are actually signing up to build
          </h2>
          <p className="mt-3 max-w-2xl text-muted">
            The happy path is a weekend. The table below is the part that keeps coming back: every
            row is a bug report, a platform difference or a security review waiting to happen, and
            every one of them sits between your agent and the code it needs to read.
          </p>

          <div className="mt-8 overflow-hidden rounded-xl border border-border">
            <div className="hidden grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)_minmax(0,1fr)] gap-6 border-b border-border bg-surface px-5 py-3 sm:grid">
              <p className="font-mono text-[11px] tracking-widest text-subtle uppercase">
                What the agent needs
              </p>
              <p className="font-mono text-[11px] tracking-widest text-subtle uppercase">
                Building it yourself
              </p>
              <p className="font-mono text-[11px] tracking-widest text-primary uppercase">
                LLMScribe
              </p>
            </div>
            {ROWS.map((row, i) => (
              <div
                key={row.need}
                className={
                  "grid gap-2 px-5 py-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)_minmax(0,1fr)] sm:gap-6 " +
                  (i % 2 === 1 ? "bg-surface" : "bg-bg")
                }
              >
                <p className="text-sm font-medium text-fg">{row.need}</p>
                <p className="text-sm leading-relaxed text-muted">{row.yours}</p>
                <p className="text-sm leading-relaxed text-fg/90">{row.ours}</p>
              </div>
            ))}
          </div>

          <p className="mt-6 max-w-2xl text-sm leading-relaxed text-muted">
            None of it is novel. All of it is tedious, and it is the same tedium in every harness
            that ships its own file tools — which is the argument for one layer instead of{" "}
            <span className="text-fg">n</span> of them.
          </p>
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">What we refuse to add, on purpose</h2>
          <p className="mt-3 max-w-2xl text-muted">
            A layer that does more than this becomes a second agent, and then you have two systems
            guessing. These are decisions, not a roadmap:
          </p>
          <div className="mt-8 grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                title: "No shell execution",
                body: "No run, no exec. A layer that can also run rm -rf is a different product with a different risk profile.",
              },
              {
                title: "No ranking",
                body: "Search is exact and ordered by path then line. The moment results are ranked by relevance, the answer stops being reproducible.",
              },
              {
                title: "No embeddings",
                body: "No vectors, no semantic search, no similarity. If you want embeddings, take the files and embed them yourself — rag_ingest.py shows how.",
              },
              {
                title: "No summaries",
                body: "The layer supplies context; the model supplies the intelligence. Nothing here rewrites your code into a description of your code.",
              },
              {
                title: "No hosted service",
                body: "No account, no telemetry, no cloud fetch. There is no endpoint to send your repository to.",
              },
              {
                title: "No silent cuts",
                body: "Every limit is stated up front and reported when hit: truncated, truncation_note, omitted_files.",
              },
            ].map((item) => (
              <article key={item.title} className="bg-bg p-6">
                <h3 className="text-base font-medium">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{item.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <h2 className="display text-2xl sm:text-3xl">Against the alternatives</h2>

          <h3 className="mt-8 text-lg font-medium">A shell, per operating system</h3>
          <div className="mt-4 overflow-x-auto rounded-xl border border-border">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="border-b border-border bg-surface text-left">
                  <th className="px-4 py-3 font-mono text-[11px] tracking-widest text-subtle uppercase">
                    Task
                  </th>
                  <th className="px-4 py-3 font-mono text-[11px] tracking-widest text-subtle uppercase">
                    Linux / macOS
                  </th>
                  <th className="px-4 py-3 font-mono text-[11px] tracking-widest text-subtle uppercase">
                    Windows
                  </th>
                  <th className="px-4 py-3 font-mono text-[11px] tracking-widest text-primary uppercase">
                    LLMScribe
                  </th>
                </tr>
              </thead>
              <tbody>
                {AGAINST_SHELL.map((row, i) => (
                  <tr key={row.need} className={i % 2 === 1 ? "bg-surface" : "bg-bg"}>
                    <td className="px-4 py-3 text-fg">{row.need}</td>
                    <td className="px-4 py-3 font-mono text-xs text-muted">{row.linux}</td>
                    <td className="px-4 py-3 font-mono text-xs text-muted">{row.win}</td>
                    <td className="px-4 py-3 font-mono text-xs text-fg/90">{row.ours}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 max-w-2xl text-sm text-muted">
            Shell output is made for eyes: columns, colour, locale-dependent sorting, warnings on the
            same stream as results. And <span className="text-fg">grep still wins on raw cost</span> —
            201 tokens to find a string against our 493, measured on a 300-file fixture. If your
            agent can run <code className="font-mono">grep</code> and nothing else matters, use{" "}
            <code className="font-mono">grep</code>.
          </p>

          <h3 className="mt-12 text-lg font-medium">
            <code className="font-mono text-base">@modelcontextprotocol/server-filesystem</code>
          </h3>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted">
            A good tool that covers the basics, and it can write too. What it does not do:{" "}
            <span className="text-fg">.gitignore</span> semantics, a dependency graph, a Git diff,
            line-range reads, truncation reporting or secret masking. Its{" "}
            <code className="font-mono">search_files</code> matches file names in the top level of
            the directory you pass and nothing else, so it cannot answer “where is this function
            defined” at any price — on the fixture it returns <code className="font-mono">No
            matches found</code> for <code className="font-mono">*.py</code> because the code lives
            in <code className="font-mono">src/pkg000/</code>.
          </p>

          <h3 className="mt-12 text-lg font-medium">Packers such as repomix and gitingest</h3>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted">
            They answer a different question: give me everything. Handing a model the whole project
            cost <span className="text-fg">118,158 tokens</span> through{" "}
            <code className="font-mono">project_overview</code> against{" "}
            <span className="text-fg">390,006</span> measured from gitingest — 3.3× — because
            <code className="font-mono"> project_overview</code> caps content and says what it cut.
            If you have already decided to dump the repository, a packer is the right tool; this is
            for the case where you have not.
          </p>

          <p className="mt-8 max-w-2xl text-sm leading-relaxed text-subtle">
            Every figure on this page comes from the harness in{" "}
            <a
              className="text-primary underline underline-offset-4 hover:no-underline"
              href="/#benchmarks"
            >
              the repository
            </a>
            , including the comparisons we lose. Run it and disagree with us.
          </p>
        </div>
      </section>
    </>
  );
}
