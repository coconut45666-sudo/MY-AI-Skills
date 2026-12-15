# Maintaining Anchor

Run from the repository root with Python 3.11+.

```sh
python anchor/maintenance/build_package.py
python anchor/maintenance/build_package.py --check
python -m unittest discover -s anchor/maintenance/tests -v
```

[SKILL.md](../SKILL.md) contains the canonical instructions and version. Keep the basic string fields on individual lines. The [Agent Skills format](https://agentskills.io/specification) does not require a vendor tool list. The publisher is selected from the current session and the user's approved target.

The builder uses an explicit list of files and includes the repository [license](../../LICENSE). The [single ZIP](../downloads/anchor.zip) preserves the original skill header and instructions. It contains no tests, build tools or nested archives.

Regenerate the ZIP when changing packaged resources. The check compares archive paths and file bytes to the sources. Tests run offline with disposable sites and simulated exports. The guide lists documented installation paths. Local tests cannot prove availability of a particular agent, account or hosting feature.

Keep changes to this skill under `anchor/`. Keep credentials, real backups and private site projects outside the skill.
