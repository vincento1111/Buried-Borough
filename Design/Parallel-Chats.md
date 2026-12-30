# Buried Borough | Working in several chats

Use the existing project for discussions. Give each parallel coding task its own **Git worktree**. A worktree gives a chat a separate folder of project files and its own staging area. All these folders share Git history. Two chats opened in the same Local folder can still overwrite each other. Two separate worktrees can still produce conflicting changes when combined. [Git worktree guide](https://git-scm.com/docs/git-worktree)

## What I would do today

1. Keep the main game chat on **Local**. At the time of this handover, the working copy on `main` had uncommitted gameplay, character, sound and build changes, plus new files. A plain worktree from the last commit would miss them. Leave that work in place.
2. Keep the design chat focused on discussion and explicitly assigned documents. It can hand [the sword and guard brief](Early-Sword-and-Guard.md) directly to the main chat in this same folder. Ask a separate review chat to read the brief and current code without making edits. All three can work now.
3. Before splitting implementation, have the main chat check which files belong together, including new source, needed assets and the design brief. Once their owner is ready, make a **reviewed local checkpoint commit** of those specific files. There is no need to push it. Avoid a blanket `git add .`, stashing someone else’s work, or switching branches underneath a running chat.
4. For each independent implementation, open a new chat for this project and choose **Worktree** under the message box. Select the branch containing the checkpoint. Submit the task. Codex also offers a current-branch option with local changes. If you use that route, confirm the required new files are present and check what was copied before editing. A reviewed commit gives every worker the same starting point. [Codex worktree setup and local changes](https://learn.chatgpt.com/docs/environments/git-worktrees)
5. In each worktree, use **Create branch here** for work you want to keep. Choose a unique name such as `combat/sword-guard`. Codex starts a managed worktree on a commit without a named branch by default. Have each chat commit only its own changes locally and return the branch, commit ID, changed files, tests and open issues. [How Codex manages branches](https://learn.chatgpt.com/docs/environments/git-worktrees)
6. The main chat reviews and integrates one branch at a time into a clean integration checkout, then tests the combination. If the main folder still has unrelated work in progress, use a separate integration worktree or wait to integrate. **Hand off** moves a chat between worktree and Local when you want to continue there. It does not combine several feature branches. Avoid handing off into Local while another chat edits it. [Codex Handoff](https://learn.chatgpt.com/docs/environments/git-worktrees)

## Suggested division for this feature

| Chat | Location | Owns |
|---|---|---|
| Design | Local | Discussion and its own files in `Design/`. Send a new revision explicitly if a worker has an earlier copy. |
| Main game | Local | Current uncommitted work, integration, final verification and the shared playable build. Can implement combat directly if it is the only code writer. |
| Combat | Worktree, if delegated | `Duel.h`, `StrikeSteps.inl`, `BoroughPlay.*`, `BoroughAnim.cpp`, related combat code and tests. Keep attack and guard logic together. |
| Animation authoring | Separate worktree, only if new keys are needed | `Tools/Warriors/Fencing.py`, `Motion.py` and agreed animation exports. Coordinate the skeleton and import with Main. Leave runtime blending to Combat. |
| Review or playtest planning | Local, read-only | Inspect changes or propose cases. No simultaneous edits to the combat tests. |

Pick one owner for every shared file, even across branches. Keep one author for each binary asset and its source, especially `.uasset`, `.umap`, `.fbx` and audio. If two versions diverge, compare them and regenerate from the agreed source. Keep a single owner for reimports that rewrite whole directories. For a fresh task give the worker the agreed revision and paths explicitly.

## Project-specific checks

- Confirm the folder and starting point before any edits. For the parallel workers, the roots should differ and the starting commits should match the agreed checkpoint. A blank current branch can be normal before naming a managed worktree.

  ```powershell
  git rev-parse --show-toplevel
  git status --short --branch
  git rev-parse --short HEAD
  git worktree list
  Test-Path -LiteralPath 'Design\Early-Sword-and-Guard.md'
  Test-Path -LiteralPath 'Borough\Source\Borough\BoroughPortrait.h'
  ```

- Expect fresh Unreal build folders. Git LFS is configured for large assets. Check that the files you need contain real assets before building. Keep spare disk space for each checkout and its generated files. For manual worktrees prefer a short local path outside the OneDrive project folder.
- Read [AGENTS.md](../AGENTS.md) in each checkout. Use PowerShell 7 and the project’s shared limiter. Its queue serializes heavy work across terminals. Prefer headless checks while Hearthstone is running.
- **The default package destination is shared.** [PackageDemo.ps1](../Tools/PackageDemo.ps1) writes to `E:\BoroughDemo\Ink` by default, even from another worktree. Only the main chat should refresh that build. A separate package test needs a unique `-Stage` for both packaging and [CheckDemo.ps1](../Tools/CheckDemo.ps1). Separate folders do not isolate absolute output paths.

## Prompts to reuse

**Main game chat**

> Read AGENTS.md and Design/Early-Sword-and-Guard.md in this folder. Inspect the existing work and preserve unrelated edits. Implement the Road Duelist sword and guard proposal, starting with forehand → backhand → guard. Prove the block boundary and input priority, then finish the other three strikes and all guard exits. Run the limited headless checks and report what still needs visual review. Leave the shared playable build alone for now.

**Independent worker**

> Confirm your worktree root and base commit. Read AGENTS.md and the agreed brief. Work only on [task] in [owned files]. Tell me if the task requires a file another chat owns. Use the project’s resource limits. Leave the shared demo, other worktrees and unrelated changes alone. Commit only your work on your named local branch and return the branch, commit, file list, tests and remaining risks. Do not push.

**Read-only review**

> Read the design brief and compare it with the current implementation. Check the five transitions to guard, input ordering, hit detection, stamina and test coverage. Return prioritized findings with file locations. Leave all files, builds and Git state unchanged.
