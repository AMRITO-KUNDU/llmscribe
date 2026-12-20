import type { ReactNode } from "react";

export type Article = {
  slug: string;
  title: string;
  lede: string;
  date: string;
  minutes: number;
  body: ReactNode;
};

const link = (href: string, text: string) => (
  <a
    href={href}
    target="_blank"
    rel="noreferrer"
    className="text-primary underline underline-offset-4 hover:no-underline"
  >
    {text}
  </a>
);

export const ARTICLES: Article[] = [
  {
    slug: "why-every-agent-rebuilds-repository-infrastructure",
    title: "Why every coding agent rebuilds repository infrastructure",
    lede: "Read a file. Search for a string. List a directory. Every harness writes these three tools again, and every one of them gets the same details wrong in the same order.",
    date: "2026-12-20",
    minutes: 7,
    body: (
      <>
        <p>
          Open the tool list of any coding agent — Claude Code, Cursor, Codex CLI, an in-house
          harness — and you will find the same four or five entries near the top: read a file,
          search the tree, list a directory, maybe write a file. Each harness wrote them. Each
          harness wrote them because the shell is the only interface the operating system offers,
          and a shell was built for a person reading a terminal.
        </p>
        <p>
          This is not a criticism of any one harness. It is a description of a layer that nobody
          owns, and it has a cost that compounds.
        </p>

        <h2>The happy path is ten lines. The rest is the job.</h2>
        <p>
          A tool that reads a file is <code>open(path).read()</code>. What an agent actually needs
          from that call is everything around it:
        </p>
        <ul>
          <li>
            <strong>Containment.</strong> The path arrived from a model, which means it may be
            absolute, may contain <code>..</code>, may be percent-encoded, may point at a symlink
            that escapes the project. Every one of those is a real vulnerability, not a
            hypothetical.
          </li>
          <li>
            <strong>Encoding.</strong> The file may be UTF-8, UTF-8 with a BOM, cp1252 or UTF-16. If
            you write it back with the wrong one you have silently corrupted a file the user cares
            about.
          </li>
          <li>
            <strong>Size.</strong> A 40 MB minified bundle will not fit in a context window, and an
            agent that reasons from the first 8,000 characters of it has been actively misled.
          </li>
          <li>
            <strong>Truncation.</strong> Every cap needs to be reported. “Here is the file” and
            “here is the first third of the file” must not look the same to the caller.
          </li>
          <li>
            <strong>Determinism.</strong> Sort order, newline handling and timestamps differ between
            Linux, macOS and Windows. The same repository must produce the same bytes on all three,
            or your CI cannot tell a real change from a platform artefact.
          </li>
        </ul>
        <p>
          None of these is hard. All of them are forgettable, and they are forgotten in a
          predictable order: containment first, encoding second, truncation reporting last — usually
          after an agent has already reasoned from a half-read file.
        </p>

        <h2>What it costs in tokens</h2>
        <p>
          Then there is the cost that shows up in every single request. Shell output is formatted
          for eyes: columns, colour, warnings mixed into stdout. An agent has to re-parse it, and
          you pay for the re-parsing in context.
        </p>
        <p>
          We measured this rather than asserting it. On a 300-file fixture, locating one function
          cost 201 tokens through <code>grep -rn</code> and 493 through LLMScribe’s structured
          search — the shell wins that one, and it is not close, because{" "}
          <code>grep</code> is one of the best tools ever written for finding a string in a tree and
          a JSON envelope around the same answer costs more than the answer. Handing over the whole
          project, though, cost 118,158 tokens through <code>project_overview</code> against 390,006
          from gitingest. The numbers, the fixture and the raw JSON are in the repository so you can
          reproduce or contradict them.
        </p>
        <p>
          The wider evidence points the same way. Sourcegraph’s{" "}
          {link(
            "https://sourcegraph.com/blog/why-coding-agents-fail-large-codebases",
            "CodeScaleBench",
          )}{" "}
          reports one Kubernetes task where an agent with only local file tools explored for 6,000
          seconds and produced nothing, while the same model with index-backed search finished in 89
          seconds and scored 0.90 — a result won with semantic search and symbol indexes, which
          LLMScribe deliberately does not build, so read it as evidence about retrieval rather than
          about this tool. The {link("https://arxiv.org/abs/2607.24882", "Agent Retrieval Bench")}{" "}
          found that logged Codex CLI runs never touched the file that would have answered the
          question in 27–29% of 287 samples. Retrieval, not reasoning, is where these runs fail.
        </p>

        <h2>The shape of a shared layer</h2>
        <p>
          If the same fourteen operations are needed by every harness, they should exist once, with
          one envelope and one error model. That is the whole idea behind LLMScribe: fourteen
          operations — seven that read, seven that write — returning the same JSON on every
          platform, with the containment, encoding, truncation and redaction rules applied
          uniformly.
        </p>
        <pre>{`{
  "ok": true,
  "schema_version": "1.0",
  "tool": "read",
  "path": "~/projects/acme",
  "data": { "file_path": "src/api/orders.py", "content": "…" },
  "metadata": { "truncated": false, "redacted": ["stripe_key"] }
}`}</pre>
        <p>
          An envelope like that is boring, which is the point. A caller can branch on{" "}
          <code>ok</code>, check <code>truncated</code>, and know that a masked value was masked
          because <code>metadata.redacted</code> says so — rather than inferring it from the
          absence of something.
        </p>

        <h2>What the layer must not become</h2>
        <p>
          The temptation, once you own this layer, is to make it clever: summarise the file before
          returning it, rank search results by relevance, embed the repository and answer with
          similarity. Every one of those turns a deterministic interface into a second agent, and
          then you have two systems guessing instead of one.
        </p>
        <p>
          So the refusals are part of the design: no shell execution, no ranking, no embeddings, no
          summaries, no hosted service, no silent cuts. The layer supplies context. The model
          supplies the intelligence. That division is what makes the output reproducible enough to
          build on — and reproducible enough to audit.
        </p>
      </>
    ),
  },
  {
    slug: "what-a-filesystem-layer-must-refuse-to-do",
    title: "What a filesystem layer must refuse to do",
    lede: "Six things an agent-facing filesystem tool should not be allowed to do, and the specific failure each one prevents.",
    date: "2026-12-20",
    minutes: 6,
    body: (
      <>
        <p>
          Design documents usually list features. This one lists refusals, because for a layer that
          sits between a language model and your source tree, the refusals are the design.
        </p>

        <h2>1. It must not run commands</h2>
        <p>
          The obvious feature request is a <code>run</code> tool: the agent already needs to run
          tests, so why not give it one? Because a filesystem layer that can execute arbitrary
          commands is not a filesystem layer — it is a shell with a JSON wrapper, and every project
          that shipped one had to build an allowlist to make it survivable. Allowlists fail open
          eventually: a new binary, a flag, a shell metacharacter, an argument that is interpreted
          as a path.
        </p>
        <p>
          LLMScribe runs exactly one subprocess, <code>git</code>, with an argument list rather than
          a shell, a timeout, a minimal environment and bounded output. No external diff or textconv
          drivers, because those are configured in the repository you are reading.
        </p>

        <h2>2. It must not rank</h2>
        <p>
          Ranking feels like an improvement. Twenty search hits, ordered by relevance, is obviously
          nicer than twenty ordered by path. It is also a guess — and a guess that changes with the
          model, the query and the day. When results are ranked, two runs of the same command on the
          same tree can return different answers, and a bug report becomes impossible to reproduce.
        </p>
        <p>
          Search here is exact and ordered: filename matches first, then content matches by path and
          line. Paging is stable for the same reason — an <code>offset</code> cannot repeat or skip
          a match, because the order does not depend on anything but the tree.
        </p>

        <h2>3. It must not rewrite your code into a description of your code</h2>
        <p>
          A previous version of this project had a <code>--compress</code> flag that reduced a
          Python file to its signatures and docstrings. It was removed, and the reason is worth
          keeping: the output was not the file. An agent that edits what it is given writes a
          signature back over a body, and the result is valid Python with the function gone.
        </p>
        <p>
          The same flag family included <code>--max-tokens</code>, which filled a context budget in
          alphabetical path order — so a tight budget bought <code>.github/</code>,{" "}
          <code>CHANGELOG.md</code> and <code>README.md</code> and never reached <code>src/</code>.
          What replaced both is narrower and honest: <code>--depth</code> bounds the tree,{" "}
          <code>--lines</code> reads part of one file, and <code>project_overview</code> caps
          content at 400,000 characters and lists the files it dropped.
        </p>

        <h2>4. It must not cut silently</h2>
        <p>
          Every limit is a lie unless it is reported. A model that receives the first 50 of 300
          matches and is not told will confidently answer questions about the 250 it never saw. So
          each cap carries its own field: <code>truncated</code>, <code>truncation_note</code>,{" "}
          <code>omitted_files</code>, <code>has_more</code>. The limits themselves are ordinary —
          1,000 matches, 50 files per batch, 400,000 characters, 200,000 for a diff, 2 MB per file —
          and they live in one module so they cannot drift between the CLI, the server and the
          library.
        </p>

        <h2>5. It must not write carelessly</h2>
        <p>
          Reading is recoverable. Writing is not. Three rules follow, and all three are in the
          write path:
        </p>
        <ul>
          <li>
            <strong>Same guards as reading.</strong> No absolute paths, no <code>..</code>, no
            symlinks, nothing outside the project root — enforced on the argument, not on the
            resolved path after the fact.
          </li>
          <li>
            <strong>Atomic.</strong> Write a temp file, then rename. An interrupted write leaves the
            original intact rather than a half-written one.
          </li>
          <li>
            <strong>Stale-aware.</strong> <code>read</code> returns a <code>revision</code>; pass it
            back as <code>expect_revision</code> and a file that changed in between is refused with{" "}
            <code>conflict</code> instead of overwriting someone else’s work. An edit is an exact
            string replacement, so it fails loudly on no match or an ambiguous one rather than
            changing the wrong place.
          </li>
        </ul>

        <h2>6. It must not hand a model a raw credential</h2>
        <p>
          The layer’s job is to put code in front of a model, which makes it the last place a secret
          should pass unmasked. A hardcoded key in <code>src/config.py</code> would otherwise travel
          to whatever provider the agent is talking to.
        </p>
        <p>
          Redaction is on by default on every surface, including the MCP server. An agent cannot
          turn it off; a human can, with <code>--no-redact</code> or{" "}
          <code>redact=False</code>. Matching is deliberately conservative — high-confidence token
          shapes with fixed replacements, so a commit hash is not eaten and the output stays
          repeatable. When something is masked the result says so, because silence is
          indistinguishable from “no secrets here”. It will not catch everything, and it does not
          claim to: it is defence in depth, not a substitute for access control.
        </p>

        <h2>The test for the next feature</h2>
        <p>
          Every proposal gets the same four questions: does it stay repeatable, does it work
          entirely locally, does it remove a step the user would otherwise do by hand, and can it be
          expressed with the existing limits and error model without a new concept? A no to any of
          the first three is usually a no. Most feature requests that fail still point at a real
          problem — with a smaller, in-scope answer.
        </p>
      </>
    ),
  },
];

export function articleBySlug(slug: string): Article | undefined {
  return ARTICLES.find((item) => item.slug === slug);
}
