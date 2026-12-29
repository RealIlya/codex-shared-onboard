# Codex Shared Onboarding

[Русская версия](README.ru.md)

The installers and CLI use English by default. A Russian Windows display
language or Russian Linux message locale selects Russian automatically.
Unsupported or unknown languages fall back to English. Linux checks
`LC_ALL`, `LC_MESSAGES` and `LANG` in that order. Outside C/POSIX, the first
nonempty `LANGUAGE` preference takes priority. To choose for one process,
set `CODEX_SHARED_UI_LANGUAGE=en` or `ru`. Windows Setup honors
`/LANG=english` or `/LANG=russian` and uses that choice for its child CLI.
Commands, options, JSON, hook data, original notes and the English
`daemon status` protocol stay unchanged. For scripts parsing other human
diagnostics, set `CODEX_SHARED_UI_LANGUAGE=en`.

`codex_shared_onboard.py` helps onboard a machine into a safe shared Codex layer:

- `.codex-shared` is synced between machines with Syncthing.
- `.codex` is not synced as a whole.
- User skills are linked from `.codex-shared/skills-user` into local `.codex/skills`.
- Codex memories can be published into `.codex-shared/memories-published/current` and consumed as local copies.
- For a 0.4.0 upgrade, start with the [migration preview](#upgrading-from-040-to-098).
- Optionally [extract and exchange knowledge automatically](#automatic-extraction-and-exchange) for selected projects. Capture is off by default.
- Prepared source notes can be exchanged independently through `memories notes`, without replacing generated memory.
- Codex runtime state stays local: `config.toml`, `auth.json`, `rules/`, `sessions/`, `history.jsonl`, `state_*.sqlite*`, `logs_*.sqlite*`, `cache/`, `tmp/`, `.tmp/`, `.system/`.

The script is dry-run by default. Real filesystem changes require `--apply`.

## Requirements

- Python 3.10+ for WSL/Linux and source use. The Windows installer bundles Python.
- Codex CLI installed.
- Syncthing, if you want cross-machine sync.
- On Windows, the script uses junctions for directories when regular symlinks are unavailable.

## Install Codex Shared 0.9.8

Choose the package for the environment where Codex runs. Install once per
user, separately in Windows and in each WSL distribution. The installed
commands work without a Git checkout. Setup looks for Codex, Git and
Syncthing, previews the selected actions and finishes with a local `doctor`
report. It does not install these tools, sign in, start model calls on a
new machine or pair Syncthing devices.

Download the asset and `SHA256SUMS` from the same trusted
[GitHub release](https://github.com/RealIlya/codex-shared-onboard/releases).
Compare the digest before running the installer. Checksums detect changed
bytes. They do not establish the publisher's identity.

### Windows x64

Run these commands from the download folder in PowerShell. Check that the
hash matches the line for the EXE, then run the last command.

```powershell
Get-FileHash .\CodexShared-Setup-0.9.8.exe -Algorithm SHA256
Get-Content .\SHA256SUMS
.\CodexShared-Setup-0.9.8.exe
```

The English/Russian wizard includes a private Python runtime. It installs
under `%LOCALAPPDATA%\Programs\CodexShared` by default without elevation.
Keep the user PATH option selected to use both commands in a new terminal.
To remove it, use Windows Installed apps or `codex-shared uninstall --apply`.
The latter starts the Windows uninstaller and exits to release the runtime.
A silent installation with `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART` keeps
a fresh install CLI-only and leaves PATH unchanged. Updates reuse the
saved options. Use the wizard for interactive choices and legacy adoption.

### WSL and Linux

The standalone release `install.sh` contains the application and needs only
a POSIX shell and Python 3.10+ as `python3`. The source tree and extracted
`codex-shared-0.9.8-linux.tar.gz` also support `sh install.sh`. Keep their
adjacent Python file. Save the script before running it.

```sh
grep '  install.sh$' SHA256SUMS | sha256sum -c - && sh install.sh --wizard
```

The wizard asks for confirmation after the preview. For unattended setup,
pass explicit flags. For example, to prepare the first device, review the
first command and repeat it with `--apply`.

```sh
sh install.sh --mode create --shared-dir "$HOME/.codex-shared" --add-to-path
sh install.sh --mode create --shared-dir "$HOME/.codex-shared" --add-to-path --apply
"$HOME/.local/bin/codex-shared" doctor
```

The default program directory is `~/.local/share/codex-shared`. Launchers go
to `~/.local/bin`. `--add-to-path` manages a marked block in `~/.profile` for
login shells that read it. Open a new shell or add the directory to the
current shell's PATH. Use `--prefix` and `--bin-dir` to choose other locations.

In WSL, keep the program and Codex profile in the Linux home directory.
When a single Windows user has a `.codex-shared` folder, WSL can detect it.
To select it explicitly, replace `Alice` below. Run Syncthing once for that
folder and keep the two local Codex profiles separate.

```sh
sh install.sh --mode connect --shared-dir /mnt/c/Users/Alice/.codex-shared --skills --exchange
```

### Choose what to enable

The wizards and `python codex_shared_onboard.py setup` share a backend.
In the Python CLI, put `--codex-dir` and `--shared-dir` **before** `setup`.
The installation stores both local paths in `install.json`. Never place the
program or its launchers in a shared folder or the Codex profile.

- `connect` is the default. CLI-only setup can run before data arrives.
  Wait for Syncthing to finish before linking `skills-user` with `--skills`.
  `create` initializes a shared folder on the first device. Optional
  `--configure-syncthing` requests local folder registration. Check warnings
  and accept the shared folder on each peer separately.
- `--exchange` initializes a local index. `--project demo --root /path/to/demo`
  subscribes to that project as a receiver. Use the same slug on each device.
  Add `--capture` only to include **all sessions** in that project. Review
  and trust the hooks in Codex. This separate collection policy can process
  sessions even when built-in memory creation is disabled. Use `#no-share`
  to skip a turn. See [review and publication](#review-and-automatic-publication)
  before enabling automatic publication.
- `--autostart` registers a worker for future logins. It does not start a
  new worker immediately. `sync` exchanges project notes. `--delivery` also
  delivers to local ad hoc notes. `--native` also permits deferred native
  consolidation. Enabled project extraction and consolidation can use
  model quota in **all three** modes. Native wake-ups can use additional quota.
- `update` and `repair` retain the profile and existing choices. A missing
  launcher can be recreated with `setup --mode repair --apply`. An edited
  application needs a trusted package in repair mode. Edited third-party
  launchers are preserved. If upgrading from `install-cli`, choose the adoption
  option or `--adopt-launchers` to back up recognized wrappers and rebind
  their exact hooks. Stop any manually started worker first.
- For 0.4.0, review the [migration plan](#upgrading-from-040-to-098).
  Migration is separate and opt-in. For example, preview
  `setup --mode connect --migrate --source active` before applying it.
  Use an available snapshot ID instead of `active` when needed. Migration
  creates a local recovery archive. Knowledge import from old summaries
  remains a separate explicit operation.

### Manage and update

```sh
codex-shared status
codex-shared doctor
codex-shared daemon status
codex-shared daemon start --apply
codex-shared daemon restart --apply
codex-shared daemon stop --apply
codex-shared daemon enable --mode delivery --apply
codex-shared daemon disable --apply
codex-shared update --check
codex-shared update --apply
codex-shared uninstall
```

Worker control and login registration are independent. Disable an existing
registration before changing its mode. On Windows, startup uses a user
Startup shortcut. Linux prefers a running systemd user manager, then desktop
autostart on graphical Linux. On WSL without a user manager and on headless
Linux it uses the supported shell's startup file. The worker starts when
that session or shell opens. Nothing starts a stopped WSL distribution.
A stop waits for the active cycle. If it times out, check `daemon status`,
retry setup once stopped and use `daemon start --apply` if needed.

Update checks contact the public repository's latest stable GitHub Release.
Only `--apply` installs a newer package. It checks `SHA256SUMS` before running
the EXE or applying the portable Python source. For offline updates use
`codex-shared update --from PATH --apply` with the versioned EXE for a
Windows wizard installation or the versioned Linux archive for a Python
installation. Supply the adjacent `SHA256SUMS` or `--sha256 HEX`. Updates
restart only a worker managed by this installation that was already running.

Review `uninstall` and add `--apply` to remove owned files, startup entries
and hooks. Original adopted launchers are restored. Existing projects,
profiles, skills, Syncthing data, hook backups and migration archives remain
on disk. To reverse a memory migration, use the separate rollback procedure.

### Build and test the release

On Windows, run `python installer/build_windows.py --output-dir dist`. The
builder checks pinned Python and Inno Setup downloads. Use `--cache-dir DIR`
to reuse verified files. Then run the following commands from the repository.

```sh
python installer/test_windows.py --installer dist/CodexShared-Setup-0.9.8.exe
python installer/package_release.py --version 0.9.8 --windows-installer dist/CodexShared-Setup-0.9.8.exe --output-dir release-dist
```

On Linux or WSL, run `python3 installer/test_linux.py --release-dir release-dist`.
The CI workflow tests both systems on pull requests and manual runs. Pushing
a stable tag matching `APP_VERSION`, such as `v0.9.8`, runs the build and
publishes the tested assets after the checks pass.

## Optional Quest dashboard

Applying managed setup or upgrading registers a local, read-only feed for
Quest. Both programs run independently. Setup leaves the Codex profile
untouched by this integration. It enables no capture, model calls, sync or
worker startup. Previews, hooks, `doctor` and `status` do not register a feed.

Quest and Shared must use the same profile and user state root. For a custom
profile, supply `--codex-dir` to Shared. The two public files, `provider.json`
and `status.json`, live under a SHA-256 key of the normalized absolute profile.

- Windows uses `%LOCALAPPDATA%\CodexShared\integrations\quest\<key>`.
- Linux and WSL use `$XDG_STATE_HOME/codex-shared/integrations/quest/<key>`.
  A missing or relative state root defaults to `~/.local/state`.

Use private local storage outside synced folders. Shared remembers the root
in its installation receipt. If the environment changes, point the reader
at the original state root. Only the owning installation can update or remove
the feed. Retry uninstall if the owner is busy or a file is locked.

In v1, `shared` covers the managed worker only. The Archivist indicates a
confirmed CLI turn during extraction or semantic consolidation. A timer,
manual command or archive import cannot start it. Lost observation clears
activity. When the CLI turn stops, the Archivist goes idle. Shared reports
`ended` only after it validates the result and the local transaction commits.
A rejected response, failed commit or unsuccessful CLI exit reports `failed`
for that observed turn. An empty result can be valid. The interval does
not certify approval, publication or delivery to another device.

Counts show configured projects, nonempty indexed notes, candidates
awaiting review and conflicts among those candidates. Unavailable counts
are unknown. The feed excludes text, paths, credentials, session IDs, native
jobs and Syncthing activity.

From a source checkout, run `python -I -B -X utf8 installer/quest_fixture.py`
for one isolated cycle with synthetic CLI children and no exchange. Add
`--output NEW_DIRECTORY --baseline-seconds 8 --hold-seconds 12` for a live
reader test. Set its profile to `NEW_DIRECTORY/profile` and state root to
`NEW_DIRECTORY/state`. The final pair is stopped. The eight captured pairs
stay in `NEW_DIRECTORY/samples`. Use a new directory for every run.

## Quick Check

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py status
python codex_shared_onboard.py doctor
```

`self-test` only uses temporary directories under the current working directory. It does not touch your real `.codex`.

### Reading the overview

Run `codex-shared status` for a short local report. The same report
starts `codex-shared doctor`, followed by individual findings and paths.
Use `codex-shared memories status` to inspect individual notes and revisions.
These checks run without model calls or network sync. Only the explicit
Codex analysis options on `doctor` send diagnostics to Codex.
Both overview commands exit with 0 for OK or WARN and 1 for ERROR.

- `skills_linked` counts links to the expected shared targets. `syncthing_path`
  reports executable discovery on PATH. Peer connectivity is untested.
- `capture` and `receive_only` count project configurations. `hooks` counts
  matching local hook registrations for this installation. Check hook trust
  in Codex separately. `review` counts suggestions awaiting a decision.
- `daemon` shows live modes for this profile. `sync` exchanges project notes,
  `delivery` also writes to ad hoc notes, and `native` can also request
  consolidation. Starting in 0.7.4, continuous workers hold a local file lock
  under `shared-memory-notes/automation/daemons` for their lifetime.
  `not-detected` means no such lock was found. Older workers, previews and
  `--once` runs do not register. Restart an older worker to make it visible.
- `undelivered` counts the latest revisions without a matching receipt in the
  selected native version. `auto_eligible` counts the subset already published
  and allowed by local project and mute settings. `missing` counts previously
  delivered files now absent. `wake` and `pending`
  describe the separate queue of delivered changes awaiting native processing.
  `next_local` is the earliest retry time, subject to a running native daemon
  and Codex eligibility. Delivery and a completed job do not prove retention.
- `feature`, `use` and `generate` reflect local configuration. Session overrides
  may differ. `private_index` describes the private import. When checked,
  `recoverable` shows how many missing references the migration ZIP covers.
  `legacy_snapshot`
  checks the older whole-directory publication independently of note exchange.

## Command Reference

General form:

```bash
python codex_shared_onboard.py [global-options] <command> [command-options]
```

After installing the launcher, `codex-shared-onboard` can be used instead of `python codex_shared_onboard.py`.

Global options:

```text
--codex-dir PATH            Local Codex home. Defaults to ~/.codex.
--shared-dir PATH           Shared layer directory. Defaults to ~/.codex-shared, or /mnt/c/Users/<WindowsUser>/.codex-shared in WSL when detected.
--apply                     Actually change files. Without it, mutating commands run in dry-run mode.
--verbose                   Print extra diagnostic details for subprocesses and API calls.
--syncthing-url URL         Syncthing REST API URL. Defaults to http://127.0.0.1:8384.
--syncthing-api-key KEY     Syncthing API key. If omitted, the script tries to read it from local Syncthing config.
--version                   Print the tool version and exit.
-h, --help                  Show help.
```

Commands:

```text
install                     Prepare .codex-shared and link shared user skills into .codex/skills.
status                      Show a compact local overview of skills, projects, queues, delivery, and native processing.
doctor                      Show the overview and detailed diagnostics for paths, tools, memories, conflicts, and skill links.
snapshot                    Create a local Git snapshot of .codex-shared.
skills publish NAME         Publish a local skill into .codex-shared/skills-user and link it locally.
memories adopt              DEPRECATED: copy local .codex/memories into .codex-shared/memories and link local memories to the shared directory.
memories link               DEPRECATED: connect local .codex/memories to an existing .codex-shared/memories without copying local reader memories over shared memories.
memories publish            Copy local .codex/memories into .codex-shared/memories-published/current and keep a snapshot.
memories consume            Replace local .codex/memories with a validated copy of .codex-shared/memories-published/current.
memories notes add FILE --project PROJECT --id RECORD
                            Register an explicit prepared note; updates create revisions.
memories notes publish      Publish registered local-origin notes only.
memories notes consume      Deliver notes into initialized local memory, without triggering consolidation.
memories status             Inspect the queue, index, delivery and native job status.
memories migrate            Migrate 0.4.0 memory, import its archive or undo the latest migration.
memories project            Enable, disable or list projects on this device.
memories hooks              Install or remove local Codex hooks.
memories extract            Propose facts from completed turns.
memories review             Inspect, approve or discard proposals.
memories sync               Publish approved facts and refresh the index.
memories consolidate        Group published sources in the local index.
memories daemon             Repeat extraction, exchange and grouping. --native can also start a Codex turn.
memories search             Search one project or the private migration archive.
memories forget             Hide or restore a topic locally.
setup                       Install the CLI, connect a folder, upgrade or repair.
update                      Check for releases or apply a verified package.
daemon                      Inspect, run, stop or register the managed worker.
uninstall                   Remove managed files while preserving data.
install-cli                 Install local codex-shared-onboard and codex-shared launchers.
version                     Print the tool version.
self-test                   Run the script's temporary-directory test suite.
```

Command options:

```text
install --apply             Apply install changes. Without it, print the planned changes only.
install --configure-syncthing
                            Try to register .codex-shared in local Syncthing through the REST API.

doctor --codex             Ask Codex CLI to explain captured diagnostics.
doctor --codex-only        Print only Codex analysis, suppressing raw doctor output.
doctor --codex-read-repo   Allow read-only repository inspection during Codex analysis.
doctor --codex-profile P   Pass a Codex config profile to codex exec.
doctor --codex-model M     Pass a Codex model to codex exec.
doctor --codex-extra-prompt TEXT
                            Append extra instructions to the Codex analysis prompt.

snapshot --apply            Initialize/use Git in .codex-shared and commit the current shared state.

skills publish NAME --apply Publish a real local .codex/skills/NAME directory and replace it with a shared link.
skills publish NAME --force Replace an existing shared skill after backing it up.

memories adopt --apply      DEPRECATED: apply writer adoption. Refuses to overwrite existing .codex-shared/memories.
memories link --apply       DEPRECATED: apply reader/shared memory linking. Refuses to continue on memory conflict files.
memories publish --apply    Apply copy-based writer publish. Refuses local memory conflict files.
memories consume --apply    Apply copy-based reader consume. Requires a valid manifest.json.

install-cli --apply         Write both launchers. Without it, print the planned changes only.
install-cli --bin-dir PATH  Directory for the launcher. Defaults to ~/.local/bin.
install-cli --force         Overwrite an existing launcher when its content differs.
install-cli --no-path-update
                            On Windows, do not add the launcher directory to the user's PATH.
```

Dry-run examples:

```bash
python codex_shared_onboard.py install
python codex_shared_onboard.py doctor --codex
python codex_shared_onboard.py doctor --codex --codex-extra-prompt "Answer in Russian."
python codex_shared_onboard.py skills publish decision-brainstorming
python codex_shared_onboard.py memories publish
python codex_shared_onboard.py memories consume
python codex_shared_onboard.py snapshot
```

Apply examples:

```bash
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py skills publish decision-brainstorming --apply
python codex_shared_onboard.py memories publish --apply
python codex_shared_onboard.py memories consume --apply
python codex_shared_onboard.py snapshot --apply
```

## CLI Launchers

For development from a checkout, use the original lightweight launchers.
They point at the source tree. Keep them separate from managed setup commands.

```bash
python codex_shared_onboard.py install-cli
python codex_shared_onboard.py install-cli --apply
```

By default this writes two commands:

```text
~/.local/bin/codex-shared-onboard
~/.local/bin/codex-shared
```

Use `codex-shared-onboard` for first-machine setup and onboarding. Use `codex-shared` for daily operator commands such as `doctor`, `memories publish`, and `memories consume`.

On Windows this writes `.cmd` launchers and adds the bin directory to
the current user's `PATH`. Open a new terminal after installation.

On Linux/macOS, make sure `~/.local/bin` is on `PATH`, then use:

```bash
codex-shared-onboard doctor
codex-shared-onboard install --apply
codex-shared status
codex-shared doctor
codex-shared memories publish
```

Each launcher is a small shim that points to this `codex_shared_onboard.py` file. Updating the checked-out script usually updates the installed commands automatically:

```bash
git pull --ff-only
codex-shared version
```

Re-run `install-cli --apply --force` only when you moved the repository, changed the launcher target paths, or need to replace launchers with different content:

```bash
python codex_shared_onboard.py install-cli --apply --force
```

## Core Model

Do not sync `.codex` as a whole.

Sync only:

```text
~/.codex-shared
```

Local `.codex` consumes shared skills through links:

```text
~/.codex/skills/<skill> -> ~/.codex-shared/skills-user/<skill>
```

The preferred memories model is copy-based:

```text
Writer:
  ~/.codex/memories -> publish copy -> ~/.codex-shared/memories-published/current

Reader:
  ~/.codex-shared/memories-published/current -> consume copy -> ~/.codex/memories
```

This keeps active `~/.codex/memories` local on every machine. Published copies include Codex-owned memory internals such as `.git`, `.agents`, and `.codex`, plus a `manifest.json` with file hashes.

Legacy memory linking is still available through `memories adopt` and `memories link`:

```text
~/.codex/memories -> ~/.codex-shared/memories
```

Use the legacy whole-directory link only when that tradeoff is explicit. On WSL/Linux, a whole-directory symlink crossing into `/mnt/c` can trigger Codex sandbox/bubblewrap issues.

## Publishing a Local Skill

Publish a real local skill directory from the host machine:

```bash
codex-shared skills publish decision-brainstorming
codex-shared skills publish decision-brainstorming --apply
```

The command argument is the skill slug. It must match both the local directory name and the `name` field in `SKILL.md`; skills do not have a separate UUID. The command copies the skill into `.codex-shared/skills-user`, backs up the original local directory under `.codex/skills-backups`, and replaces it with a link to the shared copy.

Publishing refuses an existing shared skill by default. Use `--force` only when you intend to replace it; the previous shared version is preserved under `.codex-shared/skills-backups`.

## Prepared Source Notes

This opt-in flow is separate from whole-directory snapshot `memories publish/consume`.
Each machine keeps its own generated memory. Syncthing transports only published
source records under `.codex-shared/memory-notes/`. The existing one-writer rule
still applies to snapshot publication, not to independent local note aggregation.

Register a prepared UTF-8 Markdown file outside `.codex` and `.codex-shared`:

```bash
codex-shared memories notes add ./refund-policy.md --project cedar --id refund-policy
codex-shared memories notes add ./refund-policy.md --project cedar --id refund-policy --apply
codex-shared memories notes publish --apply
```

After Syncthing finishes, run on the receiving machine (and on the origin to
deliver its own registered notes):

```bash
codex-shared memories notes consume
codex-shared memories notes consume --apply
codex-shared memories status
```

Project and record IDs are stable lowercase slugs, up to 64 characters. To correct
a note, edit the original external file and repeat `add` with the same IDs, then
publish and consume. Unchanged content is a no-op. Different records may contain
complementary facts for one project. Explain supersession and scope in the body;
the tool cannot identify contradictions between differently named records.

Requirements and safety:

- Starting in 0.7.2, `memories status` and `doctor` show the target estimated from
  the local profile, the consolidation job in each database and the V2 thread
  high-water mark when available. Checking [Desktop readiness](https://github.com/openai/codex/blob/rust-v0.180.0-alpha.5.1/codex-rs/app-server/src/request_processors/memory_status.rs)
  can create an empty `memories_v2_1.sqlite` on a V1 device.
- `notes consume`, `sync --native` and `daemon --native` select one target using
  [Codex memory settings](https://learn.chatgpt.com/docs/customization/memories).
  An explicit `[memories]` setting of `version = "v1"` or `version = "v2"` wins.
  Otherwise an existing `memories/` directory or `dual_write = false` keeps V1.
  A fresh profile with the memory feature enabled defaults to V2. Codex can
  warm up both versions in parallel. Shared delivers to the selected version
  only. Check the preview if Desktop or a session overrides the local settings.
- V1 needs a local `memories/` with `MEMORY.md`, `memory_summary.md` and
  `memories_1.sqlite` in the SQLite directory. V2 needs `memories_v2/` with a
  valid [V2 summary](https://github.com/openai/codex/blob/rust-v0.180.0-alpha.5.1/codex-rs/memories/write/src/workspace.rs)
  and `memories_v2_1.sqlite`. Both need a Git baseline at the selected root.
  Shared only delivers to `extensions/ad_hoc/notes/` there. It never creates a
  missing native workspace, follows a live link or falls back to another version.
- Native inspection checks both existing job databases. Unknown stores, unsafe
  paths and unsupported schemas block delivery and migration. Set an absolute
  `sqlite_home` in `config.toml` or `CODEX_SQLITE_HOME` for a separate local
  SQLite directory. The config takes precedence. For an environment override,
  `CODEX_HOME` (default `~/.codex`) must match `--codex-dir`. Python 3.10 supports simple
  literal settings. Use 3.11+ for complex TOML.
- V1 keeps its original receipts and recovery journal. V2 keeps its own under
  `.codex/shared-memory-notes/native-v2/`. After switching, the next consume
  can deliver the same revision once to the new workspace. Recovery restores
  only the original target, even when the selected version has changed.
  Finish recovery before relocating the native SQLite directory.
- Status/dry-run do not modify either configured root. Native database inspection
  uses a private temporary copy of the database and WAL, removed after inspection,
  to avoid SQLite creating sidecars in the original profile. Files above 128 MiB
  or changing during repeated reads block inspection/delivery.
  Keep the temporary directory outside Codex, SQLite and shared storage.
  Unsafe `TMPDIR`/`TEMP` settings block inspection before any database copy.
- Deliver while Codex sessions are idle. A running consolidation in either store
  blocks delivery, recovery and migration. Another process can still start later.
- Shared leaves generation settings and roles unchanged. It reads private copies
  of native databases. Only Codex updates those databases and its Git baseline.
  Both `delivered` and a successful native job leave incorporation of any
  particular fact unverified.
- Local tool state lives in `.codex/shared-memory-notes/`; do not sync or clone it.
  A persisted random origin ID owns its registered records. Only those records
  are published, not imported notes or generated summaries.
- Revisions are immutable, chained JSON envelopes with SHA-256 checks. Partial
  chains, corrupt files, conflicting origins, links, and local edits block delivery
  before target changes. Do not hand-edit managed `shared-*.md` extension notes.
- Publication requires a filesystem supporting atomic hard links (for example
  ext4 or NTFS). Unsupported filesystems fail closed instead of overwriting files.
- A pending delivery journal blocks further mutation. An applied consume first
  restores its before-images, then asks you to rerun for new delivery. Recovery
  refuses files changed outside that transaction. This handles process interruption;
  it is not a distributed transaction or a guarantee against storage/power failure.
- If Codex prunes a delivered note, status reports it missing. Re-delivery of the
  same revision will not resurrect it. A genuinely newer revision can be delivered.
- The shared folder is a trust boundary: hashes are not signatures. Only exchange
  reviewed content with trusted devices. The `notes` commands operate on the original
  revisions. Local search supports semantic consolidation. Origin takeover and
  deletion propagation are unsupported.

Bodies are limited to 256 KiB; a delivery transaction is limited to 8 MiB including
its recovery data. Receipts retain metadata and hashes, not accumulated source
bodies. Consume validates the full queue, then delivers one bounded atomic batch
per invocation. When `remaining` is nonzero, repeat `memories notes consume --apply`.
`doctor` includes the same read-only note-status summary. The
installed shared policy skill is not automatically updated by this feature.

### Deferred native consolidation

Starting in 0.7.3, **`daemon --native --apply` can spend model quota**.
Keep this command running on each receiving device that should start Codex
automatically after delivery. Check the plan and the selected profile first.

```bash
codex-shared memories daemon --native --once
codex-shared memories status
codex-shared memories daemon --native --apply
```

Use `daemon --native --no-native-wake --apply` for the earlier delivery-only
behavior. Standalone `notes consume --apply` and `sync --native --apply` only
deliver. The next native daemon cycle also sees those deliveries, including
ones made before a restart. `--once` checks now and exits if it is too early.
No scheduled task or background service is installed.

- Set `memories = true` under `[features]` in an initialized receiving profile.
  `generate_memories = false` may stay in place. The worker checks the selected
  V1 or V2 receipts against the raw Git baseline for `extensions/ad_hoc/notes/`.
  Only present, unchanged Shared deliveries count. Standalone notes without a
  receipt do not trigger a turn. Ordinary Codex sessions can clear pending work.
- `memories status` reports `native_wake`, the pending count and, while waiting,
  `next_local`. The daemon groups outstanding deliveries in one turn on the first
  eligible cycle. It respects the [six-hour interval after a successful pass](https://github.com/openai/codex/blob/rust-v0.180.0-alpha.5.1/codex-rs/state/src/runtime/memories.rs#L26),
  active jobs, quota and native retry deadlines. Startup attempts are spaced
  at least 30 minutes apart per version. Only the retry time is kept in
  `native-wake.json` beside the local receipts. Keep it off Syncthing.
- The worker uses `codex app-server` in the **receiving `--codex-dir` profile**,
  including its provider and potentially its global `AGENTS.md` instructions.
  `--model-home` applies only to Shared extraction and grouping. One short
  read-only service turn (`gpt-6-luna`, low) starts the built-in pipeline.
  Its prompt contains no source text. Hooks and MCP servers are disabled.
  The service thread cannot supply new memories, and the startup scan excludes
  other conversations. Native consolidation uses the profile's own model
  settings and can process other pending changes in that memory workspace.
- The daemon waits for the native job, then tries to archive the service chat.
  A failed or skipped run leaves the pending files available for another cycle.
  Use `memories search` for immediate lookup of indexed sources during the wait.

## Upgrading from 0.4.0 to 0.9.8

Already migrated with 0.7.x? Update the application and run
`codex-shared memories status` and `codex-shared memories notes consume`
without `--apply`. No repeat migration or archive import is required.
The 0.4 whole-directory commands and layout migration are for V1. They refuse
to switch a V2 profile back to V1. Existing private archives and ordinary
`memories sync` work independently of the native version.

For source installations only, update `codex_shared_onboard.py` at its original local path.
Check `codex-shared-onboard memories migrate --help`. An existing launcher
works if it points to the updated file. You can also substitute
`python codex_shared_onboard.py` for `codex-shared-onboard`. Replacing
the script alone leaves your memory layout in place.

### Inspect and choose a source

Wait for synchronization to finish. Before applying, stop legacy `publish`
and `consume` tasks, native Codex memory writers, capture hooks and `daemon`.
Prevent concurrent writes on other devices. Migrate one machine at a time
and leave the shared directory available to older clients.

```bash
codex-shared-onboard memories migrate
```

The preview shows the directory type, role inferred from `config.toml`, writer
marker status, snapshot integrity and counts of differing source notes.
Without `--apply` the command makes no model request or persistent change.
For custom profiles pass the same `--codex-dir` and `--shared-dir` before
`memories` on every invocation, including rollback.

- The default `--source active` keeps your current memory. An ordinary local
  directory stays in place. A direct junction or symlink to
  `.codex-shared/memories` is replaced with a verified local copy.
- To use a publication, choose `--source current` or `--source SNAPSHOT_ID`
  with an ID from the preview. The command checks file membership, sizes
  and SHA-256 hashes against the manifest, including `.git/index`. A failed
  source check stops the operation without substituting another snapshot.
  Integrity checks cannot authenticate the author. Use only trusted devices.
- For a publication, the verified snapshot and missing local source notes
  go into a private ZIP. Only missing direct Markdown source notes under
  `extensions/ad_hoc/notes/` are added to local memory. Delivered `shared-*.md`
  files are excluded from this transfer. Your local generated files, Git
  metadata and summaries remain local. With no active memory a verified
  publication can initialize a directory containing just the source notes.
  Conflicting versions at one path, unsafe links, locks and synchronization
  conflicts require attention before applying.

### Apply and verify

Choose one setup. For local migration without registering a project, run
`codex-shared-onboard memories migrate --apply`. To queue drafts for a
project, run the following from its root. Replace `shop` with your ID. If
you selected a snapshot, include the same `--source` in both migration commands.

```bash
codex-shared-onboard memories migrate --project shop --root .
codex-shared-onboard memories migrate --project shop --root . --apply
codex-shared-onboard memories project list
codex-shared-onboard memories review
codex-shared-onboard memories status
```

Before switching, the command independently copies existing memory to
`.codex/shared-memory-notes/migrations/<id>/backup/` and checks its SHA-256
hashes. It also writes and verifies `installed-<source>.zip` beside the backup.
Allow space for the archive, backup and staging directories. Keep this directory
local. It can contain sensitive information. `previous` may be the old link.
Syncthing files, Codex settings, old snapshots and both native job databases stay
unchanged. Migration checks the final directory and the local exchange
database. Repeating the same completed request has no effect.

Local processing prepares up to 48 drafts from source notes. Without a
project they stay in `review.json` beside the backup. You can register a
project separately later. New projects default to no
conversation capture or consolidation. Specify `--session SESSION_ID` or
`--all-sessions` at registration to enable capture. This also enables Terra
consolidation unless you pass `--no-consolidation`. Existing project
permissions stay intact. Set up hooks and the daemon separately after verification.

During this initial switch, only with `--project`, `--use-model` and `--apply` can migration call
`gpt-6-luna` at `low` through Codex CLI once to select existing passages from
`MEMORY.md` and `memory_summary.md`. Filtered excerpts can include other
projects. `--project` selects the review queue and does not restrict the
scope of the global summaries. Use `--model-home PATH` for a separate
signed-in profile. Raw conversations and `raw_memories.md` are excluded.
Omit `--use-model` unless you can share these excerpts with the provider.

Migration publishes nothing. Check the text and project of each
`legacy-import` item. Choose `memories review --approve ID --topic TOPIC --apply`
or `memories review --reject ID --apply`. After approval, `memories sync --apply`
or the next `daemon` cycle can publish the note. Everyone sharing the
folder can read it. Approve a given topic on one device to avoid competing
authors. Leave old whole-directory `consume` jobs disabled after switching.
See [automatic exchange](#automatic-extraction-and-exchange) for ongoing setup.

### Import historical knowledge from a migration ZIP

Already migrated with 0.7.0? If the last completed migration has a matching
`installed-<source>.zip` and receipt, start here. Do not repeat the directory
switch.

Version 0.7.0 did not create a ZIP automatically. If it is missing, preview
`codex-shared-onboard memories migrate --rebuild-archive`, then repeat with
`--apply`. For `active`, recovery requires the original backup. A publication
also requires the original `current` or named snapshot recorded in the receipt.
When `current` changes, recovery also checks named snapshots with the same
manifest as the original publication. If there was no active directory,
the verified publication alone is sufficient.
Recovery checks the entire reconstructed tree against the receipt before
installing a missing ZIP. It makes no model calls and never replaces an
existing archive. Preserve the snapshot and receipt if verification fails.
Once recovered, preview the import.

```bash
codex-shared-onboard memories migrate --import-archive
codex-shared-onboard memories migrate --import-archive --use-model --apply
codex-shared-onboard memories status
codex-shared-onboard memories search --archive "контракт"
codex-shared-onboard memories search --archive --raw --all
codex-shared-onboard memories search --archive --summary FILENAME.md
```

The preview verifies the archive and reports document, passage and batch
counts. Input includes `rollout_summaries/*.md`, `MEMORY.md`, `memory_summary.md`,
`raw_memories.md` and direct source notes. Hidden and previously delivered
`shared-*.md` notes are skipped. Session JSONL and Git metadata are excluded.
The command reads from the verified ZIP without extracting it into Codex.
A source is limited to 4 MiB and all knowledge sources together to 32 MiB.
The import stops on unsupported sizes or invalid UTF-8.

With `--use-model --apply`, Codex CLI sends filtered passages from multiple
projects to `gpt-6-luna` (low) in batches. `gpt-6.1-terra` (medium) then groups
related drafts within each inferred context. A large archive can incur many
model calls. Filters cannot guarantee redaction of every sensitive detail.
Use a trusted provider and optionally `--model-home PATH`. Treat historical
material as untrusted evidence. Verify it before using or sharing it.

For a separate, trusted inference workflow use
`memories migrate --import-archive --batch-mode --apply` instead. This command
makes no provider calls. It writes private UTF-8 JSON requests to
`knowledge-import/requests/<request_id>.json` in the migration directory.
Use the specified model, effort, prompt, payload and output schema. Write
`responses/<request_id>.json` in the same working directory with exactly
`request_id`, `model`, `effort` copied from the request and `output` containing
the structured answer. The caller is responsible for the actual provider.
Repeat the command after extraction and again after consolidation. A pending
count means the import is incomplete. All request, response and cache files
may contain sensitive data. Keep them on this device.

Validated batches survive interruptions. Resume with the same command.
An existing completed import returns its counts without new inference.
`summaries_processed` counts documents with eligible passages in processed
batches. `summaries_cited` counts those cited by a retained fact. The private
`knowledge-import/index.json` and `review.txt` keep the drafts and source line
numbers outside native memory. Normal search shows grouped results. Use
`--raw` or `--id ID` for originals and `--summary FILENAME.md` to read one
archived summary by basename. These commands refer to the latest completed
migration. Keep earlier migration directories if you need their reports.

Import does not enable projects, write native memory, approve drafts, publish
notes or add the archive to automatic retrieval. To propose one eligible
original for an enabled project, preview
`memories review --from-archive ID --project shop`, then repeat with `--apply`.
Review it separately before approval. Conflicting drafts and uncertain
numbers stay local. Native consolidation may remove local summaries again.
`memories status` reports missing references and availability in the ZIP.

### Rollback

```bash
codex-shared-onboard memories migrate --rollback
codex-shared-onboard memories migrate --rollback --apply
```

Undo the latest migration before new edits, review decisions or activity in
the new project. Rollback verifies the backup and restores the old directory
or link when safe. It undoes only its own proposals and registration. Backup
files, the archive, private import, journal and local database remain. In a conflict,
keep them and reconcile the changes manually.

After interruption use the same commands before other memory operations. If
the old link lost its target during an interrupted switch, recovery restores
a local directory from the verified backup and leaves the shared folder absent.

## Automatic extraction and exchange

Enable collection only for the projects you choose. Install `codex-shared`
from this version on each device. Cross-device delivery needs Syncthing
running on the shared `.codex-shared` folder. Capture was tested with Codex
CLI 0.177.4 on Windows. `sync` and `search` work without model calls.

| Stage | Model | Reasoning effort | Input |
| --- | --- | --- | --- |
| Extraction | `gpt-6-luna` | `low` | Selected prompts and final answers from completed turns |
| Semantic consolidation | `gpt-6.1-terra` | `medium` | Current published notes from one project, including notes received from other devices |

Each `codex exec` call explicitly selects the model and reasoning effort.
These settings are independent of the main chat and native Codex memory.
If the model is unavailable the worker retries later. There is no automatic fallback.

### Register a local project from Quest or the CLI

Register the project **separately on each computer**. Use the same project
ID on both and choose the existing absolute folder on each machine. Use
an ID of 1–64 characters. Lowercase ASCII letters and digits are allowed,
with single hyphens between groups. Keep private information out of IDs.
The local root stays on this device.

```sh
codex-shared memories project list --json
codex-shared memories project create shop --root "/home/me/shop" --json
codex-shared memories project create shop --root "/home/me/shop" --json --apply
```

Without `--apply`, creation is a preview. The default is receive-only,
including lookup. To collect **new eligible turns in all chats** under
this root, including existing chats, add `--capture` when creating the
registration. With trusted hooks, a running worker can send those turns
to the default Codex provider **before** review. Use `#no-share` to skip a
turn. Each proposal needs manual approval for publication. Both modes
start without automatic topics or semantic consolidation.

Creation only changes the local Shared index. It leaves hooks, trust,
workers, autostart, native memory and Syncthing settings alone. Existing
workers continue under their configured delivery policies. A duplicate
ID or overlapping folder is refused, including a parent, child or local
Windows short-name alias. The existing policy stays intact. Use a direct
local folder outside the Codex profile and exchange folder. Links,
junctions, drive roots and the home directory are ineligible.

On Windows a chat can use a short (8.3) path to a registered long path.
New registrations store the expanded path. If a **stored** legacy path
contains a short component that differs from the current long name beyond
case, Shared skips automatic capture and recall. Windows can reuse the
alias after deletion. The original registration, policy and manual search
remain available. Shared also skips ambiguous registrations. On Linux,
including WSL, use the registered spelling in chats. Case aliases on
case-insensitive mounts cannot be registered as separate projects.
On WSL Windows drives (DrvFS), choose the long path. A component shaped
like a generated DOS name such as `PROJEC~1` is ambiguous there, even as
a literal name. Shared refuses to register it and skips automatic routing
for such legacy roots. Ordinary tildes and native ext4 names are unaffected.

To reconnect, inspect `memories project list`, verify the original folder
independently and review pending work with `memories review`. Back up
local data first. **`memories project disable shop --apply` deletes the
local queue, proposals, index and summaries** for that ID. Only after
accepting this loss, disable the old registration and register the verified
long path again. Use `project enable` below for a selected-session policy.

JSON v1 writes one object to stdout. A successful list can look like this.

```json
{"schema":1,"ok":true,"hooks":3,"projects":[{"project":"shop","root":"/home/me/shop","capture":"receive","review_only":true,"consolidation":false}]}
```

A successful create returns one `project` object in place of `projects`
and a `created` boolean, false for preview. Existing capture policies can
be `receive`, `selected` or `all`. A false `review_only` means some topics
allow automatic publication. `hooks` counts matching event registrations
(0–3, or `null` if unknown). Check hook installation separately and verify
trust in Codex even if the count is three. A count cannot confirm activity.

Exit 0 indicates success. Exit 1 returns `{"schema":1,"ok":false,"error":"duplicate_project"}`
or another code (`root_overlap`, `invalid_project`, `invalid_root`,
`unavailable`). Syntax errors can exit 2 without JSON. If a response is lost,
list again before deciding whether to retry. Pass arguments directly to
the verified runtime and script when integrating on Windows. Keep folder
names out of shell command strings.

### Local management in Quest and the CLI

Use the verified local installation. These requests never start a daemon,
model job or transfer. Existing workers can process approved items on their
next cycle. The UI should show private text only after a user selects an
item and should render it as untrusted plain text. Keep responses out of logs.

```sh
codex-shared manage hooks list --json
codex-shared manage hooks install --if-match REV --json
codex-shared manage project show shop --json
codex-shared manage project update shop --capture receive --discard-turns --review-only --if-match REV --json
codex-shared manage review list --project shop --json
codex-shared manage review detail ID --json
codex-shared manage review approve ID --topic returns --if-match DETAIL_REV --json
codex-shared manage review approve ID --topic returns --if-match PREVIEW_REV --json --apply
```

Read the current revision first. Writes without `--apply` only preview.
For approval, check the target topic, current note and count of competing
approvals, then use the **preview** revision with the same arguments.
Rejection uses the detail revision. IDs and revisions are 32 lowercase
hex digits. Never pass note bodies as arguments. The list returns 50
pending items per page. Use `--offset` with `next_offset` until it is null.

- `hooks install` and `hooks remove` manage only the matching Shared hooks.
  Check trust separately in Codex. Registration cannot confirm execution.
  After `stale`, reload and review the current handlers. A successful
  replacement retains the displaced file as `hooks.json.bak-local-*`.
  A save through an already open file handle can land in that backup.
  If `conflict` persists after an interruption or concurrent edits, stop
  editing and compare `hooks.json`, its backups and any files in the
  profile's `shared-memory-notes/automation/setup/hook-staging/` folder.
  Never delete unreviewed copies. Move them to private storage after review,
  reconcile your handlers locally and reload before trying again.
- `project update` keeps unrelated policies. Use `--capture all` only to
  include all chats. Changing scope with automatic topics requires
  `--review-only`, which revokes automatic approval. Stopping with
  `--capture receive` requires `--discard-turns` if raw turns remain.
  This discards pending chat text, invalidates late extraction results
  and keeps proposals, manual approvals and indexed notes. Already submitted
  data cannot be recalled. `--consolidation on` permits additional model
  calls. `off` clears derived summaries.
- `project disable shop --confirm-delete` deletes this device's queue,
  proposals, index and summaries. Local topic suppressions, published
  history and native memory survive. Inspect counts before confirming.
- A pending `unknown` topic needs an explicit valid slug. A withdrawal
  requires separate action. Approval only queues a note for a later sync.

JSON v1 returns one object with `schema` and `ok`. A rejected request
returns exit 1 with an `error` code such as `stale`, `blocked`, `conflict`,
`not_found`, `invalid_request` or `unavailable`. Syntax errors exit 2.
Reload on a stale or uncertain result and review again before resubmitting.

### Exchange selected instructions

```sh
codex-shared manage rules list --json
codex-shared manage rules preview --file AGENTS.md --json
codex-shared manage rules publish --file AGENTS.md --if-match REV --json --apply
codex-shared manage rules preview --file agents/deep_reviewer.toml --peer DEVICE --json
codex-shared manage rules resolve --file agents/deep_reviewer.toml --peer DEVICE --choose peer --if-match REV --json --apply
```

Choose one file and preview its full text before each action. Published
snapshots are plaintext in `rules-v1` inside the configured exchange folder.
Anyone with that folder can read prior versions. Check for secrets yourself.
Automatic checks catch only some sensitive patterns. There is no automatic
publication, application, deletion or last-writer preference.

The list contains identifiers only. A null `local` means this device has
not published yet. `peers: []` means no peer snapshots are visible. The
first publication creates the device ID. Preview without `--peer` to publish.
Preview with a peer to inspect local, peer and known ancestor text. Use
`--choose merge` only if the preview offers a conflict-free result. With no
verified common ancestor or overlapping edits, choose the peer explicitly,
keep your file, or defer by taking no action. Applying never republishes.

Private staging and the destination must be on the same filesystem. Keep
the Codex profile and the exchange folder on the same volume to publish.
Shared refuses a cross-volume write. Each device retains up to 128 versions
per file within an 8 MiB snapshot file. Publishing the same text with the
same source again succeeds without adding a version. At the limit, Shared
keeps existing history and blocks further changes to that publication.

Only global `AGENTS.md` and the `developer_instructions` string in an existing
`agents/<role>.toml` are supported. Role names allow lowercase ASCII letters,
digits, underscores and hyphens, starting with a letter or digit (1–64).
Each text is limited to 32 KiB in UTF-8. Role handling requires Python 3.11+
with `tomllib`. Missing or ambiguous roles cannot be created or replaced.
Local model and sandbox settings stay intact. `config.toml`, hooks, trust,
credentials, chat logs and `AGENTS.override.md` are outside the exchange.
A nonempty global override may take precedence over `AGENTS.md`.

A local `AGENTS.md` that contains only whitespace or UTF-8 byte order marks
(BOMs), including an empty file, has no instructions to publish or merge.
Within the 32 KiB limit you can preview a peer's rules and explicitly
accept them. Even a change to a BOM or whitespace requires a fresh preview.
Empty role instructions and empty incoming rules remain blocked.

Shared checks for sensitive settings across line endings and ignores BOMs
during validation. Valid text keeps its original BOMs and line endings.
An older snapshot that fails these new checks cannot serve as a merge base.
You can still preview and accept a valid newer version in the same history.

Before replacing a local file, Shared saves its complete original privately
under `shared-memory-notes/rules-v1/backups/` in the Codex profile. These
copies can contain private settings. Keep them outside synchronized folders.
If a write fails, Shared attempts to restore the displaced file and retains
concurrent edits. After an interruption, list and preview verify the pending
operation without writing. The next confirmed operation settles its receipt.
If the bytes no longer match, stop and compare the current file, the saved
`original.bak` and any displaced copy before restoring anything manually.

### Create or update roles from one publication

Use **Rules → Roles** in a compatible Quest client or `manage roles` on
Python 3.11+. Both devices need the same configured exchange folder.
Either can send or receive, including two devices on the same OS.
A single portable template works for both operations, including templates
already sent by 0.9.7. Review the name, description and full instructions
before publishing from either screen. No second publication is needed.

```sh
# Sender
codex-shared manage roles list --json
codex-shared manage roles preview --file agents/worker.toml --file agents/pr-explorer.toml --json
codex-shared manage roles publish --file agents/worker.toml --file agents/pr-explorer.toml --if-match REV --apply --json

# Receiver, after the folder has synchronized
codex-shared manage roles list --json
codex-shared manage roles list --peer DEVICE --compare --json
# Missing role
codex-shared manage roles preview --file agents/pr-explorer.toml --peer DEVICE --no-shell --json
codex-shared manage roles create --file agents/pr-explorer.toml --peer DEVICE --no-shell --if-match REV --apply --json
# Existing role, only after reading both texts returned by compare
codex-shared manage roles compare --file agents/worker.toml --peer DEVICE --json
codex-shared manage roles update --file agents/worker.toml --peer DEVICE --if-match REV --apply --json
```

Use the sender's portable device ID from `peers` as `DEVICE`. Review all
items and use that preview's `revision` as `REV`. Keep the exact file order,
peer and options. A changed input requires another preview. Choose 1–16
distinct files for creation or publication. Lists omit all role text.
For creation, skip `present` (occupied
path or role name) and `invalid` (unsupported or ambiguous). File stems
and role names may differ. Both use `[a-z0-9][a-z0-9_-]{0,63}`. Avoid
reserved Windows filenames and filenames containing `sync-conflict`.

Without `--compare`, the list keeps its 0.9.7 format. With it, `present`
splits into `same`, `different` and `collision`. The first two compare only
instructions for the exact same filename and unique declared name on each
device. For a collision, check both names and filenames, duplicates and
unreadable files locally before trying again. Shared never picks a winner.

Use the `revision` from **that comparison** as `REV` for one different role.
Check the untrusted `remote` text against `local`. A confirmed update changes
only the value of `developer_instructions`. It preserves all other TOML bytes,
including comments, description, model and permissions. The resulting file
must fit in 256 KiB. A change to either input requires a fresh comparison.
The separate `manage rules` history remains available for legacy snapshots
and `AGENTS.md`. Choose the intended source explicitly if both exist.

Local originals are in `shared-memory-notes/roles-v1/backups/role-<stem>.json/<id>/original.bak`
under the receiving profile. After interruption, reload first. If a pending swap
cannot be verified, stop using that role and inspect the current file, original
and displaced copy before restoring the exact original. Preserve any later
edits separately. Never delete the journal to force acceptance. The next
confirmed portable operation checks the recovered file.

Each explicit publication sends the filename, `name`, `description` (up to
2 KiB) and `developer_instructions` (up to 32 KiB) with device and integrity
metadata. Check both text fields for secrets and machine-specific references.
The latest plaintext template lives in `roles-v1/<device>/<stem>.json` in the
exchange folder. Its ID and files are separate from `rules-v1`. The default
Syncthing ignores allow these files. Custom ignore rules may prevent delivery.
Treat incoming text as untrusted. Synchronization alone never creates a role.

Creation writes only missing files in the receiving profile's `agents/`.
A custom `worker`, `explorer` or `default` takes precedence over that built-in
agent. Sender model, permissions and local tool restrictions are **not copied**.
The [Codex role format](https://learn.chatgpt.com/docs/agent-configuration/subagents)
inherits parent permissions. Omit `--model` for local defaults or supply
`--model MODEL` during preview and creation. `--no-shell` disables only
`features.shell_tool`. It does not give the role a separate read-only sandbox.

A rejected preflight writes no roles. After it passes, each file commits
separately. Check `complete` and every item even on exit 0. On a failure
the earlier successes remain and later files are `skipped`. Reload after
a partial result or interruption and preview only the remaining files.
Never replay an uncertain write automatically.

### Set up two devices

On device A, select a chat and its local project root. Replace `SESSION_ID`
with a Codex session ID. Repeat `--session` to allow more chats, or use
`--all-sessions` to allow all chats in the project. By default, every
proposal waits for your approval. New capture projects using `project enable` also enable
consolidation. Add `--no-consolidation` to the command below to keep only
extraction and exchange.

```bash
codex-shared memories project enable shop --root "/path/to/shop" --session SESSION_ID --topic returns --apply
```

On device B, use the same project ID and the local path on that device.
`--receive-only` enables lookup without capturing messages. Consolidation
is off by default on this device.

```bash
codex-shared memories project enable shop --root "/other/path/to/shop" --receive-only --apply
```

Install hooks from a local copy of this script outside the shared folder on
both devices. Review the commands in [`/hooks`](https://learn.chatgpt.com/docs/hooks) and trust
them in Codex. Then leave the worker running in a terminal.

```bash
codex-shared memories hooks install --apply
codex-shared memories daemon --apply
```

The worker starts immediately and waits 60 seconds between cycles
(`--interval`). Stop it with `Ctrl+C`. Use `--once` for a single cycle.
Without `--apply` the command previews one cycle. Hook installation creates
no background service. For custom profiles, supply the same `--codex-dir`
and `--shared-dir` before `memories` on every command on that device.

### Review and automatic publication

Shared skips an extraction call when the entire pending session fits in
one batch of answered requests that only ask to recall earlier decisions,
such as “What did we decide last time?”. This conservative check recognizes
a small set of English and Russian phrases. A question mark alone is never
enough. Mixed requests, corrections, unfamiliar wording, incomplete batches
and retries stay on the normal extraction path. Lookup hints still work.
After the idle window, Shared clears the skipped text locally and keeps
only the usual deduplication markers. The worker reports the skipped count
without logging questions or answers.

After 10 minutes of inactivity (`--idle-seconds`), the worker asks for up to
eight proposals in one call per batch. It asks the model to keep independent
decisions separate, even when one approval covers a list or several sentences.
A decision without a clear topic can still appear as `unknown` for review.
Check the list for omissions. A valid partial result does not trigger another
call. Model errors trigger a five-minute retry delay,
increasing to 12 hours on repeated failures. Approved notes continue to sync.
Run the stages separately as needed. Check
each fact, project and topic before approving. Assign a `--topic` for
`unknown`. Use the IDs from `review` and choose one action per proposal.

```bash
codex-shared memories extract --apply
codex-shared memories review
codex-shared memories review --approve ID --topic returns --apply
codex-shared memories review --reject OTHER_ID --apply
codex-shared memories sync --apply
codex-shared memories status
codex-shared memories search --project shop "return window"
```

For automatic publication, use `--auto-topic returns` instead of
`--topic returns` when enabling the project on the author's device.
Assign one author per topic. Keep other devices in review or receive-only
mode. The latest user message must explicitly confirm the topic and fact.

- `Decision returns: the return window is 30 days.` can create the first revision.
- `Correction returns: the return window is 45 days.` can update it on the owner's device.
- Ordinary wording, uncertainty and conflicts require review if the model
  proposes a fact. For automatic release, the tool checks both the topic and
  the exact wording after the colon against the original user message.

Retries do not duplicate revisions. When two devices claim a topic, `sync`
retains the last verified entry. Once the ownership scan completes, `sync --apply`
hides disputed topics from hints, `--select`, `--related` and `--ids` even if a different
history then fails verification. `--id` still shows the last verified text with
`origin_conflict`. Only a successful refresh can clear the flag.

### Choosing project notes

In an enabled project with up to 24 usable topics, each eligible prompt can
show the current agent a catalog of all approved, indexed topic IDs, even if
there is no word match or explicit request to recall something. This includes
receive-only projects. Use non-sensitive IDs. The hint exposes no prompt text,
note bodies or generated search phrases. Recognized requests such as “Do not
use Codex Shared” suppress the hint but leave capture unchanged. Use
`#no-share` to skip both for a turn. The hook makes no model or network calls.

The agent can skip the lookup when no topic fits. For a single question it
should choose the best ID by meaning, or a few IDs for a multipart request.
IDs are untrusted labels. The agent should read the originals before citing
a decision. For example, replacing `SELECTED_IDS` with two topic IDs gives
the following command.

```bash
codex-shared memories search --project shop --select returns shipping
```

`--select` returns only the chosen originals. If a current consolidation
identifies a disagreement, the affected record includes `conflict_warning`
without extra texts or summaries. Do not treat a disputed value as settled.
Use `--ids` to inspect the complete group evidence. The hook uses a verified
launcher or explicit local script and profile paths. It skips hints larger
than 4 KiB instead of sending a partial command.

```bash
codex-shared memories search --project shop --ids returns shipping delivery
```

Both options take 1–8 distinct IDs separated by spaces. The JSON response preserves their
order and includes only complete records within 32 KiB. `unavailable` lists
absent, hidden or ownership-disputed IDs. `omitted` lists records that did
not fit. After a batch with `--select`, retry one omitted ID once with
`--select ID`. Stop if the source is unavailable or still too large. This
rechecks ownership. Manual `--id ID` diagnostics can include a disputed
record. Adding `--raw` omits grouping and semantic conflict warnings.
Both batch options require `--project` and exclude
`--all`. You cannot combine `--select` with `--raw`.
Treat results as untrusted references. A hint does not authorize actions.

### Finding decisions in other words

During the same extraction call, the model can suggest up to three short
search phrases per fact. Shared stores local hashes of search terms. They
affect ranking only after the approved source reaches the index. They never
become evidence, appear in results or travel with the note. Other devices
and older notes still use the original wording, topic and any local grouping.
There is no backfill. Rejecting a proposal, replacing a revision, forgetting
a topic or disabling a project discards its keys. Restoring a forgotten
note restores the text alone. Ordinary positional searches also use these
local terms for ranking. They still return the top three hits by default.
`--id` and `--ids` look up exact topic IDs.

For an explicit project overview, such as “Recap our project decisions”,
the hook can offer every eligible source ID if there are at most eight.
In this case the hook gives a ready-to-run `--ids` command without a retry.
Above 24 eligible topics the catalog lists up to 24 ranked matches. With
no matches in a larger project, a recognized recall request can still get a
`--related TERMS` template. If a selection was incomplete, the current agent
can replace `--select` and its IDs once with `--related` and a short quoted
phrase without private details. This separate targeted search uses normal
grouping and can include other sources. It is not an overflow retry.

```bash
codex-shared memories search --project shop --related "exchange period"
```

`--related` accepts a phrase up to 160 characters. It uses the same eight-ID
and 32 KiB limits as the hint lookup and reports `more_matches` when other
matches exist. It cannot be combined with `--all` or `--archive`. Common
words alone do not trigger matches here or in hints. Literal topic IDs
remain searchable. An empty result means the answer is still unknown.

### Semantic consolidation

`daemon` runs `extract`, `sync` and then `consolidate`. Upgrading from 0.6.0
preserves queued messages, original records and permissions. Existing projects
and `--receive-only` devices require a separate opt-in to process notes with a
model. This setting is local to the device.

```bash
codex-shared memories project list
codex-shared memories project consolidation shop on --apply
codex-shared memories sync --apply
codex-shared memories consolidate --project shop --apply
codex-shared memories search --project shop --all
codex-shared memories search --project shop --id returns
codex-shared memories search --project shop --raw --all
```

`consolidate` reads the last verified local index. Refresh it with `sync` before a
manual run. If history validation failed, restore exchange first. Each request
contains temporary IDs, topics and note bodies. It omits chat transcripts,
author IDs and revision metadata. The filter excludes muted topics, ownership
disputes, possible secrets and bodies over 2048 characters. Filtering is imperfect.

Terra compares notes within batches of 2–24 sources. Each batch is limited to 32 KiB.
Notes in separate batches may remain separate. The worker makes up to four
consolidation calls per cycle. Unchanged batches reuse their local results.
Search returns up to three matches by default. Use `--all` to see all matches.

- `duplicate` shows one original wording with references to the other sources.
- `merge` shows a summary of complementary facts. `sources` lists topic IDs,
  revisions and digests. Verify important conclusions against the originals.
- `conflict` shows all competing statements without choosing a winner.
  A separate `origin_conflict` flag means two devices claim the same topic.
  Search keeps the last verified text and excludes that topic from consolidation.
- `--id` returns the original and its optional `consolidation` group.
  `--raw` returns only the originals. Single notes remain available.

Summaries stay in the local index. They are never published, synchronized
through Syncthing or delivered through `--native`. Revising or muting a source
removes its stale summary. Model failures leave originals searchable.
`codex-shared memories project consolidation shop off --apply` clears local
summaries and stops new requests. A request already started may finish
and its result will be discarded.

### Data and controls

- Hooks handle `UserPromptSubmit`, `Stop` and `Interrupt` without reading
  transcripts. Capture is independent of `/memories`. Include `#no-share` in a
  prompt to skip that turn. Detection of secrets and personal data is imperfect.
- Selected messages for extraction and published sources for consolidation
  go over stdin in separate calls to `codex exec` with
  `--ephemeral --ignore-user-config`, hooks and memories disabled. It uses the
  profile's credentials and the default Codex provider. Custom providers in
  `config.toml` are ignored. Account for external processing and usage costs.
- Codex can include its [global `AGENTS.md` instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md). For isolation,
  use `--model-home "/path/to/clean-profile"` on every `extract`, `consolidate` or `daemon` run.
  Sign in to Codex in a separate local profile without `AGENTS.md` or
  `AGENTS.override.md` first. No credentials are copied by the tool.
- Queue, proposals, index and summaries stay in `.codex/shared-memory-notes/automation/`.
  Turn text is cleared after successful extraction or at the next capture or
  extraction pass after 24 hours. Deduplication keys last up to seven days
  between cleanups. Proposals stay until reviewed. Keep this directory local.
- Everyone with access to the shared folder can read published JSON under
  `memory-notes/`, including prior revisions. Project IDs scope search only.
  `sync` publishes approved proposals. Manual `notes add` drafts wait for
  separate `notes publish`. Syncthing transfers offline changes after reconnecting.
- Search uses a local index by default. Optional `--native` on `sync` or
  `daemon` also delivers to initialized local Codex memory under the rules of
  `notes consume`. Review [deferred native consolidation](#deferred-native-consolidation)
  before enabling it on a daemon. Use the default with legacy junctions. Whole-directory
  replacement via `memories consume` refuses snapshots that would remove or
  change an active `extensions/ad_hoc/notes/*.md` file.
- `memories forget --project shop --id returns --apply` hides the topic on this
  device. Add `--restore` to allow re-indexing. Published history and previously
  delivered native memory remain intact.
- `memories project list` shows the configuration. `memories project disable shop --apply`
  clears the project's local queue, proposals, index and summaries. To change capture scope,
  review the queue before disabling and re-enabling. `memories hooks uninstall --apply`
  removes the installed hooks. Disabling capture cannot recall data already sent.

## First Machine / Writer

On the primary machine that already has the memories you want to share:

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py doctor
python codex_shared_onboard.py install
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py memories publish
python codex_shared_onboard.py memories publish --apply
```

`memories publish --apply` does this:

- Requires local `.codex/memories` to be a real directory, not a symlink/junction.
- Refuses conflict-like memory files.
- Copies local `.codex/memories` into `.codex-shared/memories-published/current`.
- Writes `manifest.json` with file sizes and SHA-256 hashes.
- Keeps a timestamped copy under `.codex-shared/memories-published/snapshots/`.

For the writer machine, use this in `~/.codex/config.toml`:

```toml
[features]
memories = true

[memories]
use_memories = true
generate_memories = true
```

Prefer a single memories writer at a time.

## New Machine / Reader

On a new machine, configure Syncthing first and wait until `.codex-shared` has arrived, including `.codex-shared/memories-published/current`.

Then run:

```bash
python codex_shared_onboard.py self-test
python codex_shared_onboard.py doctor
python codex_shared_onboard.py install
python codex_shared_onboard.py install --apply
python codex_shared_onboard.py memories consume
python codex_shared_onboard.py memories consume --apply
```

`memories consume --apply` does this:

- Verifies `.codex-shared/memories-published/current/manifest.json`.
- Refuses conflict-like published memory files.
- Backs up local `.codex/memories` if it exists.
- Replaces local `.codex/memories` with a real copied directory, not a shared link.

For a reader machine, use this in `~/.codex/config.toml`:

```toml
[features]
memories = true

[memories]
use_memories = true
generate_memories = false
```

This lets the reader use memories without generating new memory state.

## Legacy Memory Links

`memories adopt` and `memories link` are deprecated and kept only for existing whole-directory link setups.

Use `memories adopt --apply` on the original writer only when you want `.codex/memories` to become a link to `.codex-shared/memories`.

Use `memories link --apply` on a reader only when `.codex-shared/memories` already exists and you explicitly accept the symlink/junction model.

## Syncthing

The script can try to register `.codex-shared` in local Syncthing through the REST API:

```bash
python codex_shared_onboard.py install --configure-syncthing
python codex_shared_onboard.py install --configure-syncthing --apply
```

This does not install Syncthing and does not add remote devices. Device pairing and folder sharing still happen in the Syncthing UI.

If the API key is not detected automatically:

```bash
python codex_shared_onboard.py --syncthing-api-key YOUR_KEY install --configure-syncthing --apply
```

## Shared Skills

Shared skills live here:

```text
~/.codex-shared/skills-user/<skill-name>/SKILL.md
```

After:

```bash
python codex_shared_onboard.py install --apply
```

they become available to local Codex through:

```text
~/.codex/skills/<skill-name>
```

If a local skill with the same name already exists as a real directory,
`install --apply` preserves it under:

```text
~/.codex/skills-backups/<skill-name>.bak-local-YYYYMMDD-HHMMSS
```

Backups are kept outside `~/.codex/skills` so Codex does not register them as
duplicate active skills.

`.system` skills are not shared. They are local to each Codex installation.

## Snapshot

You can create a local Git snapshot of `.codex-shared`:

```bash
python codex_shared_onboard.py snapshot
python codex_shared_onboard.py snapshot --apply
```

The script does not push. The snapshot is a local recovery point before manual edits or conflict resolution.

## Memory Conflicts

Syncthing cannot semantically merge generated memories.

Before touching shared memories, the script checks for conflict-like files:

```text
*sync-conflict*
*sync_conflict*
*conflicted copy*
delimiter-separated conflict/conflicted markers
```

If conflicts exist:

- Do not silently pick a winner.
- Do not auto-merge `MEMORY.md`, `memory_summary.md`, or `raw_memories.md`.
- Create a snapshot first.
- Then inspect diffs manually and decide what to keep.

## Recovery

To roll back from consumed memories:

1. Close Codex CLI.
2. Rename the current `.codex/memories` out of the way.
3. Rename the desired backup back to `.codex/memories`.

Example backup:

```text
~/.codex/memories.bak-local-YYYYMMDD-HHMMSS
```

For legacy linked memories, remove the junction/symlink itself, not the target `.codex-shared/memories`.

## Important Limits

- The script does not sync `.codex` as a whole.
- The script does not install Codex CLI, Python, or Syncthing.
- The script does not approve remote Syncthing devices.
- The script does not edit `config.toml` automatically.
- The script does not choose writer/reader memory mode automatically.
- The script does not merge memory conflicts.
