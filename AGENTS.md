# Working on Buried Borough

The player may be playing Hearthstone while we work. Keep resource-intensive background work within the project's shared Windows job (20% CPU, 8 GiB committed memory, below-normal priority).

- Use PowerShell 7 with `Tools\Verify.ps1`, `Tools\PackageDemo.ps1` and `Tools\CheckDemo.ps1` for the editor, packaging and packaged combat tests. They already enter the job and use one compiler.
- For a separate heavy task, run a project script with `& '.\Tools\RunLimited.ps1' -File 'path\to\script.ps1'`. Pass named parameters with `-Parameters @{...}`. For the standalone rules test use `-File 'Tests\Run.cmd'`.
- Prefer headless tests while the player is gaming. The job limits CPU and memory. Graphics rendering and disk activity still compete with games.
