# ActOne Plugins

[![Plugin catalog](https://github.com/BeetleBot/ActOnePlugins/actions/workflows/publish.yml/badge.svg?branch=main&event=push)](https://github.com/BeetleBot/ActOnePlugins/actions/workflows/publish.yml)

Official and reviewed community plugins for [ActOne Screenplay](https://github.com/BeetleBot/ActOne-Screenplay). Use them to format a screenplay, prepare sides for an actor or extract the files in a saved project.

## Install a plugin

1. Open **Plugin Manager** from the welcome screen or press **Ctrl+K** in the editor and choose **Plugin Manager**.
2. Open **Discover**, select a plugin and review its author and permissions.
3. Choose **Install**. In **Installed**, check the box beside the plugin to enable it.
4. Return to your script and press **Ctrl+K** to find its commands.

You need a version of ActOne with the **Discover** tab. Installed plugins work offline. To try a local file, choose **Import Plugin**. For a plugin with supporting files, open the arrow beside that button and choose **Import Plugin Folder…**.

## Official plugins

| Plugin | What it does |
| --- | --- |
| [ActOne Bundle Extractor](Plugins/Official/BundleExtractor/BundleExtractor.actPlugin) | Extracts your saved project into a folder you choose. |
| [Every Line by a Character](Plugins/Official/EveryLineByCharacter/EveryLineByCharacter.actPlugin) | Creates a new script with one character’s dialogue or the full scenes where they speak. |
| [Fountain Fix](Plugins/Official/FountainFix/FountainFix.actPlugin) | Cleans up dialogue spacing, notes, title pages and Fountain formatting in one undoable edit. |

**Fountain Fix 1.0.3** fixes repeated blank-line counts between speakers and skips edits when the screenplay is already clean.

**Fountain Fix 1.0.2** reduces repeated formatting work on long screenplays. The test suite checks dialogue spacing and scene preservation on scripts of up to 12,000 lines.

### Updates and reinstalling

ActOne checks at startup up to once a day. Open **Plugin Manager → Check for updates** to check sooner. **Updates** lists changed plugins, including edits published under the same version number. Choose **Update** or **Update all**. You can also switch on automatic downloads in **Updates**.

**Reinstall** downloads the current package again, even when the content is identical. Changed code requires a fresh review before you enable it. An unchanged reinstall preserves an existing approval. **Remove** uninstalls a catalog plugin while keeping its saved preferences.

## Write your first plugin

Create a file named `SceneCount.actPlugin` in a new folder. The opening comment describes the plugin. The JavaScript below it registers a command.

```js
/* actone
{
  "id": "example.scene-count",
  "name": "Scene Count",
  "description": "Shows the number of scenes in your active script.",
  "version": "1.0.0",
  "minActOneVersion": "0.9.0",
  "api": 1,
  "scope": "script",
  "permissions": ["script.read", "ui.notifications"],
  "commands": [{"id": "count", "title": "Count Scenes"}]
}
*/
ActOne.command("count", async () => {
  await ActOne.ui.notify({ type: "info", message: ActOne.scenes().length + " scenes" })
})
```

Import the file, enable it and run **Count Scenes** from the Command Palette. ActOne imports a copy. Reimport after editing your source file. Use **View Logs** in Plugin Manager to investigate errors.

For a plugin with images or HTML, put one entry file at the top of the plugin folder and list each supporting file in the manifest’s `assets` array. Use relative paths with forward slashes. Keep the entry under 256 KiB, the opening comment within 8 KiB and the whole package within 128 files and 8 MiB.

[Author guide](https://github.com/BeetleBot/ActOne-Screenplay/blob/main/docs/plugin-documentation/getting-started.md) · [API reference](https://github.com/BeetleBot/ActOne-Screenplay/blob/main/docs/plugin-documentation/api-v1.md) · [Permissions](https://github.com/BeetleBot/ActOne-Screenplay/blob/main/docs/plugin-documentation/permissions.md) · [Editor autocomplete](https://github.com/BeetleBot/ActOne-Screenplay/blob/main/plugins/sdk/actone-plugin.d.ts)

## Submit a community plugin

Fork this repository and add one folder under `Plugins/Community/`. Include your display name in a plain text file called `AUTHOR` and your license in `LICENSE`. A short README explaining the commands, requested permissions and test steps helps reviewers.

```text
Plugins/Community/SceneCount/
  SceneCount.actPlugin
  AUTHOR
  LICENSE
  README.md
```

Use a unique, stable ID such as `yourname.scene-count`. The `actone.` prefix is reserved for official plugins. Request only the permissions your plugin needs. Open a pull request with a description and test steps. Maintainers review the code, permissions, attribution and license before merging. A successful validation run alone does not publish a submission.

## Publish and maintain

Official sources belong in `Plugins/Official/<PluginName>/`. Push changes to `main` or merge a reviewed pull request. Increment the version for a release. A correction with the same version is supported. ActOne blocks downgrades, so publish a fix at the current version or higher.

[GitHub Actions](https://github.com/BeetleBot/ActOnePlugins/actions) checks manifests, permissions, IDs, file limits, declared assets and JavaScript syntax. It tests the official examples and publisher, then builds deterministic ZIPs and signs the catalog with Ed25519. The workflow publishes the [catalog and packages](https://github.com/BeetleBot/ActOnePlugins/tree/dist/Dist) in one commit on the separate `dist` branch. Leave generated files to the workflow. A failed build leaves the previous catalog available. GitHub’s raw file cache may delay visibility for a few minutes.

Run these checks from the repository root with Python 3.10+, Node.js 20+ and OpenSSL 3.

```sh
python3 -m unittest discover -s scripts
node scripts/official.test.mjs
python3 scripts/publish.py /tmp/actone-preview
```

Local preview creates packages without signing or publishing. Only the publishing job on `main` needs the repository secret `PLUGIN_SIGNING_KEY`. Restrict write access and review workflow changes carefully. The public verification key is pinned in ActOne and checked by the publisher. Coordinate key rotation with an app release. Never commit a private key.

A plugin’s content fingerprint covers sorted relative filenames, byte lengths and file contents. ActOne also checks each ZIP’s SHA-256 against the signed catalog before installation. Removing a plugin from the source tree delists it on the next publication. Previously installed copies remain on users’ computers.
