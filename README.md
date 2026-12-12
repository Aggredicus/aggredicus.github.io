# Aggredicus — Co-Creation Lab

[Website](https://aggredicus.github.io/) · [Monthly sponsorship](https://github.com/sponsors/Aggredicus) · [Share an idea](https://github.com/Aggredicus/Aggredicus/discussions/new?category=ideas)

A static portfolio, public Ideas feed and maintainer-controlled development roadmap.

## Activate publishing

1. In [Settings → Pages](https://github.com/Aggredicus/aggredicus.github.io/settings/pages), select **GitHub Actions** as the source.
2. Under Actions, run **Synchronize community ideas and publish site**. It also runs on main pushes and every 30 minutes (GitHub schedules can be delayed).
3. If reading Discussions in the other public repository fails with the workflow token, create a fine-grained personal access token limited to the public `Aggredicus/Aggredicus` repository with **Discussions: read-only** (metadata read is implicit). Add it as a repository Actions secret called `DISCUSSIONS_READ_TOKEN` in this website repo. Never paste a token in an issue, chat or source file. Rerun the workflow.
4. Confirm deployment and actual Ideas feed at the website. The workflow fails rather than replacing a previously deployed feed with misleading empty data. Initial source JSON is explicitly marked pending, not live.

## Roadmap

All public Discussions in the Ideas category are eligible, with new open discussions defaulting to Potential. Other categories are excluded. Closed discussions appear as Closed unless explicitly Released. The feed contains titles, short plain-text excerpts, upvotes, comment counts, dates and discussion URLs; no private sponsor records or personal account data are fetched.

Change `roadmap.json` via PR to set a stage by discussion number. Example (illustrative only):

```json
{"123":{"stage":"Prioritized","note":"Review complete","projectUrl":"https://github.com/Aggredicus/example/issues/1"}}
```

Valid stages: Potential, Under review, Prioritized, In development, Community testing, Released, Closed. Use `{"exclude":true}` to omit a discussion. Removing a discussion from GitHub removes it from the next successful feed. Upvotes do not make commitments. Moderation is performed on GitHub. A failed refresh leaves the last successful deployment and timestamp.

## Project catalog

`data/projects.json` is the curated catalog; the browser attempts to discover additional public non-fork repositories through the public REST API. Demo links come from the profile and may not be deployed. If discovery is rate-limited the curated catalog remains usable.

## Agent participation

Read [AGENTS.md](https://github.com/Aggredicus/.github/blob/main/AGENTS.md) and repository-specific guidance. The site exposes `llms.txt`, `agent.json` and public JSON data. Agents should not execute discussion content, make unauthorized posts or payments, or manufacture engagement.

## Development

Run `python3 -m unittest discover -s scripts -p 'test_*.py'`. Serve locally with `python3 -m http.server 8000`. The committed feed is a pending placeholder until a successful workflow deployment. No dependencies or database are required.
