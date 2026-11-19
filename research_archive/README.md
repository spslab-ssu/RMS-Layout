# Research workspace snapshot

This directory preserves research materials that were maintained beside the
RMS-Layout repository in the local development workspace. The originals remain
in their original folders. Snapshot date: 2026-11-19, before implementing RENS.

| Directory | Contents |
| --- | --- |
| `experiment_notes/` | Experiment summaries, LP/MIP result tables, analysis notes, graph scripts, figures, and formulation documents |
| `presentation_revision_exp1/` | Four paired comparison graphs, the experiment 1 page preview, and the experiment conditions table |
| `exp3_snapshot/` | The separately maintained experiment 3 data and runner documents |

`snapshot_manifest.json` records each original relative path, its archived path,
and SHA-256 digest. Archive filenames use Unicode NFC normalization for portable
Korean paths. Python caches and macOS metadata are omitted.

These files are historical copies, not a second active experiment pipeline.
The active models and runners remain in the repository's `Src/`, `exp/`, and
`exp_2/` through `exp_4/` directories. Some archived scripts and documents refer
to their original local paths; adjust those paths if rerunning an archived script
from this directory. Keep any future RENS implementation in the active source
tree.

To open the repository in VS Code, open `RMS-Layout.code-workspace` at the
repository root. Its folder is the Git repository, whose `origin` is
`https://github.com/spslab-ssu/RMS-Layout.git`.

The repository's existing `.gitignore` remains in effect, including generated
`Result/` outputs, Python environments, solver logs, and explicitly local notes.
