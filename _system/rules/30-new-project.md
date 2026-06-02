## New Project Flow

Use the canonical dev-project template when you need a dedicated project workspace.

```bash
python3 _system/scripts/new_project.py "<project-name>" --track Work
```

This copies `_template-container-dev/` into `Work/<project-name>/`, renames container placeholders, and initializes git.

Then inside the new project:

```bash
cd Work/<project-name>
claude
```

Run `/setup-dev-container` inside Claude Code to finish stack, services, skills, and environment setup.
