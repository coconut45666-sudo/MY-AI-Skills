# Maintaining Anchor

The canonical source is [anchor/](../anchor/). The downloadable [WorkBuddy ZIP](../packages/anchor-workbuddy.zip) lets people install it without Git or a build step.

Run these commands from the repository root with Python 3.11+.

```sh
python tools/build_package.py
python tools/build_package.py --check
python -m unittest discover -s tests -v
```

The builder copies an explicit set of public resources and the license, retaining the lowercase `anchor/` directory. It uses the same instructions with the [WorkBuddy display fields](https://open.workbuddy.cn/docs/skill) from `_meta.json`. The source follows the [Agent Skills format](https://agentskills.io/specification). WorkBuddy's optional tool list is omitted to avoid carrying over another host's permission syntax. Neither package grants permission to publish.

Regenerate and commit the ZIP with changes to the installed skill. `--check` compares the archive paths and uncompressed bytes against the current sources. Tests use temporary files without live credentials, network access or publication.

Keep site projects, real configurations, credentials and backups outside the skill. Add matching exclusions to your own site's repository. A Git ignore file cannot filter a separate publishing tool.
