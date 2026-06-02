
## The Core Philosophy

Frontier thinking LLMs can reliably follow roughly 150–200 instructions. Claude Code's own system prompt already consumes about 50 of those slots. This means your `CLAUDE.md` is competing for a limited instruction budget. The community consensus in 2026 is that CLAUDE.md is as important as `.gitignore` — essential infrastructure, not optional documentation.

The golden rule: **for every line, ask "Would removing this cause Claude to make mistakes?" If not, cut it.**

## What to Include (the WHAT / WHY / HOW framework)

WHAT — tell Claude about the tech, your stack, and the project structure. Give Claude a map of the codebase, especially in monorepos. WHY — tell Claude the purpose of the project and what everything does. HOW — tell Claude how it should work on the project: do you use bun instead of node? How can it verify its changes, run tests, typechecks, and compilation steps?

A practical `CLAUDE.md` typically covers these sections:

1. **Project overview** — a one-liner that orients Claude. "This is a Next.js e-commerce app with Stripe integration" tells Claude more than you might think.
2. **Key commands** — dev, test, build, lint, deploy. Claude uses these exact commands when you ask it to run things.
3. **Code style rules** — but only the ones a linter can't catch. Never send an LLM to do a linter's job. LLMs are slow and expensive compared to traditional linters. Code style guidelines add instructions and mostly-irrelevant code snippets, degrading performance and eating up your context window.
4. **Architecture map** — folder structure and what lives where.
5. **Gotchas and warnings** — project-specific traps Claude wouldn't know about.
6. **References to hooks** — when your project uses hooks, CLAUDE.md should reference the hooks configuration so Claude understands what automation is already in place, preventing Claude from trying to do things the hooks already handle.

## Size Targets

Keep your root CLAUDE.md to 50–100 lines with `@imports` for detailed sections. Target under 200 lines per file. The HumanLayer team runs theirs at around 60 lines. If Claude starts ignoring your rules randomly, the file is probably too long.

## Use `@imports` for Progressive Disclosure

CLAUDE.md files can import additional files using `@path/to/import` syntax. For example:

```markdown
See @README.md for project overview
See @docs/git-instructions.md for git workflow
```

In your CLAUDE.md, list referenced files and tell Claude to read the relevant ones for the current task. Claude loads the core rules every time but only reads the deployment guide when you're actually deploying. Less context pollution, better instruction-following.

## The File Hierarchy

Claude Code discovers and merges `CLAUDE.md` files from multiple locations in order of specificity:

Home folder (`~/.claude/CLAUDE.md`) applies to all sessions. Project root (`./CLAUDE.md`) is checked into git to share with your team. Parent directories are useful for monorepos. Child directories are pulled in on demand when working with files in those directories.

Project-level CLAUDE.md is the one you commit to version control. Your global `~/.claude/CLAUDE.md` holds personal coding preferences that travel with you across projects.

## CLAUDE.md vs. Skills vs. Hooks vs. Agents

This is the key architecture insight of 2026. There are four layers: Layer 1 (CLAUDE.md) provides persistent context — the foundation. Layer 2 (Skills) provides auto-invoked knowledge packs — codified conventions. Layer 3 (Hooks) provides safety gates — deterministic callbacks. Layer 4 (Agents/Subagents) provides independent context windows for specialist tasks.

The critical distinction: CLAUDE.md instructions are advisory — Claude reads them and tries to follow them, but can decide a rule doesn't apply. Hooks are deterministic: they run shell commands unconditionally at specific events. If a rule truly must happen every time (run linter after edits, block writes to migrations/), put it in a hook, not in CLAUDE.md.

With "never run rm -rf" in CLAUDE.md, Claude followed the instruction about 70% of the time. With a hook, it's blocked 100% of the time.

Decision framework: keep **universal, always-on context** in CLAUDE.md. Put **domain knowledge and reusable workflows** in Skills (`.claude/skills/`). Put **safety-critical rules** in Hooks. Delegate **isolated tasks** to subagents.

## What NOT to Put in CLAUDE.md

Linting and formatting rules — use hooks or actual linters. Task-specific workflows — put these in separate docs and reference them. Code snippets — they go stale fast, use file:line pointers to actual code instead. Prefer pointers to copies. Don't include code snippets if possible — they become out-of-date quickly. Instead, include file:line references to point Claude to the authoritative context.

## Maintenance Discipline

Treat CLAUDE.md like code: review it when things go wrong, prune it regularly, and test changes by observing whether Claude's behavior actually shifts. You can tune instructions by adding emphasis (e.g., "IMPORTANT" or "YOU MUST") to improve adherence.

Tell it why, not just what. "Use TypeScript strict mode" is okay. "Use TypeScript strict mode because we've had production bugs from implicit any types" is better. The why gives Claude context for judgment calls you didn't anticipate.

Run `/insights` once a week. It analyzes your recent sessions and surfaces patterns — what's working, what's failing. When it tells you something useful, act on it: add a rule to your CLAUDE.md, write a hook to block a mistake you keep making, extract a repeated workflow into a skill.

## Quick-Start Workflow

1. Run `/init` in your project to generate a starter file
2. Trim it down to 50–100 lines of truly essential rules
3. Move domain knowledge into `.claude/skills/` directories
4. Set up hooks in `.claude/settings.json` for safety-critical rules (block force-push, run linters on save, etc.)
5. Check `CLAUDE.md` into git so the whole team benefits
6. Review and prune weekly based on `/insights` output

-