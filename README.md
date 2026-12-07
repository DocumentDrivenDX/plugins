# DocumentDrivenDX plugins

The plugin marketplace for [DocumentDrivenDX](https://github.com/DocumentDrivenDX),
supporting Claude Code and Google Antigravity.

## With Claude Code

```sh
claude plugin marketplace add DocumentDrivenDX/plugins
claude plugin install stemma@documentdrivendx
claude plugin install docsync@documentdrivendx
claude plugin install helix@documentdrivendx
claude plugin install innsigle@documentdrivendx
```

## With Antigravity (`agy`)

Plugins that include a root `plugin.json` or `.antigravity-plugin/plugin.json` work natively in Antigravity (App, IDE, and `agy` CLI).

**In the Antigravity desktop app or IDE (no terminal needed):** paste this prompt into a chat:

> Clone `https://github.com/DocumentDrivenDX/plugins` into `~/.gemini/config/ddx-plugins` and register its `plugins/` folder in `~/.gemini/config/plugins.json`.

**Or configure manually:** clone this repository once and point `~/.gemini/config/plugins.json` (or `.agents/plugins.json` in a workspace) at its `plugins/` directory, or inherit this repo's bundled `.agents/plugins.json`:

```json
{
  "entries": [
    {
      "path": "~/.gemini/config/ddx-plugins/plugins",
      "include_only": ["stemma", "innsigle"]
    }
  ]
}
```

Run `git -C ~/.gemini/config/ddx-plugins pull` to update. Or install individual plugins with the `agy` CLI:

```sh
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/stemma
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/innsigle
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/helix
agy plugin install https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/docsync
```

On every push to `main`, GitHub Actions also packages Antigravity-enabled plugins into reproducible `.zip` archives with a matching `marketplace.json` (`source.url` + `source.sha256`) on the rolling `antigravity-latest` release:

- Catalog: `https://github.com/DocumentDrivenDX/plugins/releases/download/antigravity-latest/marketplace.json`
- Verify locally: `agy plugin validate https://github.com/DocumentDrivenDX/plugins/tree/main/plugins/<name>`

## Plugins

| Plugin | What it does | Source |
|---|---|---|
| `stemma` | Create academically rigorous research reports and books, with citations checked against your own stored copies | [DocumentDrivenDX/stemma](https://github.com/DocumentDrivenDX/stemma) |
| `docsync` | Edit a Markdown file from your repository in a Claude Doc or Word file and sync the changes both ways | [DocumentDrivenDX/docsync](https://github.com/DocumentDrivenDX/docsync) |
| `helix` | Frame, design, evolve, and align the documents that govern a software project | [DocumentDrivenDX/helix](https://github.com/DocumentDrivenDX/helix) |
| `innsigle` | Content provenance and maker's seals for published work, with Claude Code and Antigravity transcript sync | [DocumentDrivenDX/innsigle](https://github.com/DocumentDrivenDX/innsigle) |

Directories under `plugins/` are built from each plugin's source repository. Change
a plugin there, not here. Each plugin carries its own license.
