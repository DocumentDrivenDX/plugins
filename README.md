# DocumentDrivenDX plugins

The plugin marketplace for [DocumentDrivenDX](https://github.com/DocumentDrivenDX),
supporting Claude Code and Google Antigravity.

## Claude Code

```sh
claude plugin marketplace add DocumentDrivenDX/plugins
claude plugin install stemma@documentdrivendx
claude plugin install docsync@documentdrivendx
claude plugin install helix@documentdrivendx
```

## Google Antigravity

Install an individual plugin directly from its subfolder URL (once its latest
release includes `.antigravity-plugin/plugin.json`):

```sh
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/helix
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/stemma
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/docsync
```

Or load all plugins from a local clone of this repository via
`.agents/plugins.json` (which registers `plugins/` automatically for
Antigravity workspaces and can be inherited from `~/.gemini/config/plugins.json`).

On every push to `main`, GitHub Actions also packages Antigravity-enabled
plugins into reproducible `.zip` archives with a matching
`marketplace.json` (`source.url` + `source.sha256`) on the rolling
`antigravity-latest` release:

- Catalog: `https://github.com/DocumentDrivenDX/plugins/releases/download/antigravity-latest/marketplace.json`
- Verify locally: `agy plugin validate https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/<name>`

## Plugins

| Plugin | What it does | Source |
|---|---|---|
| `stemma` | Create academically rigorous research reports and books, with citations checked against your own stored copies | [DocumentDrivenDX/stemma](https://github.com/DocumentDrivenDX/stemma) |
| `docsync` | Edit a Markdown file from your repository in a Claude Doc or Word file and sync the changes both ways | [DocumentDrivenDX/docsync](https://github.com/DocumentDrivenDX/docsync) |
| `helix` | Frame, design, evolve, and align the documents that govern a software project | [DocumentDrivenDX/helix](https://github.com/DocumentDrivenDX/helix) |

Directories under `plugins/` are built from each plugin's source repository. Change
a plugin there, not here. Each plugin carries its own license.
