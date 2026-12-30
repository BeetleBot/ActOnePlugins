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

ActOne checks at startup when at least one plugin is installed, even if disabled. A successful startup check starts a 24-hour wait. Opening Plugin Manager refreshes the catalog independently and can restore an exact match for a previously approved bundled official plugin. Open **Plugin Manager → Check for updates** to check sooner. **Updates** lists changed plugins, including edits published under the same version number. Choose **Update** or **Update all**. You can also switch on automatic downloads in **Updates**.

**Reinstall** downloads the current package again, even when the content is identical. Changed code requires a fresh review before you enable it. An unchanged reinstall preserves an existing approval. **Remove** uninstalls a catalog plugin while keeping its saved preferences.

## Create a plugin

Start with the [one-file tutorial](https://github.com/BeetleBot/ActOnePlugins/wiki/Your-first-plugin), then try a [themed panel](https://github.com/BeetleBot/ActOnePlugins/wiki/Themes). The [API reference](https://github.com/BeetleBot/ActOnePlugins/wiki/API-Reference) lists each call, its purpose, result and required access. Use the [SDK declarations](https://github.com/BeetleBot/ActOne-Screenplay/blob/HEAD/plugins/sdk/actone-plugin.d.ts) for editor completion.

[Installation and updates](https://github.com/BeetleBot/ActOnePlugins/wiki/Catalog) · [Permissions](https://github.com/BeetleBot/ActOnePlugins/wiki/Permissions) · [Submission guide](https://github.com/BeetleBot/ActOnePlugins/wiki/Publishing)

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
