# Kode plugins

The index of [Kode](https://github.com/rask-project/kode)'s plugins, which
Settings > Plugins reads to offer them and their updates:
<https://rask-project.github.io/kode-plugins/index.json>, signed
(`index.json.sig`, Ed25519; Kode is built with the public key in `index.pub`).

| Plugin | Repository |
|---|---|
| Agents | [kode-agents](https://github.com/rask-project/kode-agents) |
| CMake | [kode-cmake](https://github.com/rask-project/kode-cmake) |
| Docker | [kode-docker](https://github.com/rask-project/kode-docker) |
| Git | [kode-git](https://github.com/rask-project/kode-git) |
| Images | [kode-images](https://github.com/rask-project/kode-images) |
| Konsoll | [kode-konsoll](https://github.com/rask-project/kode-konsoll) |
| Markdown | [kode-markdown](https://github.com/rask-project/kode-markdown) |
| Qt | [kode-qt](https://github.com/rask-project/kode-qt) |
| Sufflør | [kode-sufflor](https://github.com/rask-project/kode-sufflor) |

## How it is made

- `sources.json` names each plugin's repository.
- `tools/sync.py` adds their new GitHub Releases to `index.json`: each zip
  downloaded and checked (its release's `SHA256SUMS.txt`, one folder named by
  the id, a manifest of that id, the tag's version and an SDK), listed with its
  SHA-256 and size. A release once listed never changes.
- The Publish workflow runs it on each push, every six hours and by hand,
  commits the index, signs it (`tools/sign.sh`, the
  `INDEX_ED25519_PRIVATE_KEY` secret) and publishes both files with Pages.

Kode offers each plugin's newest release for its SDK (the same major, the
same or an older minor), and refuses an index whose signature does not hold.

## A new plugin

Its repository from
[kode-plugin-template](https://github.com/rask-project/kode-plugin-template),
released with a `v*` tag; then its line in `sources.json`.
