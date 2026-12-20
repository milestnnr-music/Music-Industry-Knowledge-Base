# Changelog (knowledge base)

User-facing summary of meaningful changes to the industry model in this vault—not every git commit. Per-note history stays in each note’s `## Changelog` section. Rows run oldest first.

| Date | Summary |
|------|---------|
| 2026-12-07 | Operational scaffold: `inbox/`, `sources/` index, `networks/` hubs, `changelog/`, and organization subfolders under `entities/organizations/`. `ade8146` |
| 2026-12-07 | Content spine seeds: mechanical royalty chain (see [example_item.md](../example_item.md)). `ade8146` |
| 2026-12-09 | Addition to vault CLI - `link` auto detects references to entities and concepts, links them `ade8146` |
| 2026-12-09 | Addition of TODO list + Development path `ade8146` |
| 2026-12-09 | Specification of enforcement and music usage data types `ade8146` |
| 2026-12-11 | Package **0.2.0**. A use is an activity, and it lists which copyrights that activity can attach to: reproduction, performance, and audiovisual apply to both composition and sound recording; print publication applies to the composition only. `ade8146` |
| 2026-12-11 | A rights note, and an action that licenses or pays under a license, records one `subject` and one `use`. The mechanical royalty, the blanket license, the MLC license, and the DSP mechanical payment are reproduction of a composition. The blanket license is a catalog grant of that use. `ade8146` |
| 2026-12-11 | `vault new` requires `--subject` and `--use` for those notes. A use note accepts `--sides` and otherwise lists both copyrights. `vault validate` checks that the subject is one the use allows. `ade8146` |
| 2026-12-11 | Added a Copyright Alliance source note on licenses and royalties. `ade8146` |
| 2026-12-11 | Package **0.3.0**. Every action records one enforcement mode: negociated, required, regular, or standard. `vault validate` errors when `enforcement` is missing. `vault new` does not ask for it. The MLC license and the DSP mechanical payment are `required`. `ade8146` |
| 2026-12-12 | Package **0.4.0**: Addition of the Copyright Act of 1976 as a searchable/linkable text, with only the important sections included + tools to sync changes and additions to source note repositiories. `ade8146` |
| 2026-12-12 | A provision note is one section of enacted text. The Copyright Act reading note lists twenty Title 17 sections, and `vault sync` fills them from the current official U.S. Code. A citation such as `17 U.S.C. § 115(c)(1)` links to that heading, and the provision id is recorded in `sources`. `ade8146` |
| 2026-12-12 | Additions of some definitions and concepts such as phonorecords, distribution etc. `ade8146` |
| 2026-12-13 | Licenses are their own type. Notes live under `licenses/musical` or `licenses/nonmusical`. The blanket license moved out of `rights/monetary`; its id stays `concept/blanket-license`. A musical license names one `subject` and one `use`. A non-musical license does not. `ade8146` |
| 2026-12-13 | Package **0.4.1**. A rights note may list more than one `subject` or `use`. Every listed subject must be allowed by every listed use. The reproduction right in 17 U.S.C. § 106(1) covers both a composition and a sound recording. A musical license, and a license or payment edge, still names exactly one of each. `ade8146` |
| 2026-12-13 | Concept notes that lacked the template headings now have Scope, Related rights and objects, and Open questions. The definition already in the note stays above those sections. `ade8146` |
| 2026-12-13 | The MLC example has Facts and Notes, and the MLC blanket-license edge has Mechanism and Diagrams. `ade8146` |
| 2026-12-13 | Package **0.4.2**. A wikilink points at the note's file path, so Obsidian opens the note that already exists. `vault link` writes that path. Ids stay in `related` and `sources`. `ade8146` |
| 2026-12-13 | Existing id links, such as `concept/composition` on the mechanical royalty note, now point at those files. `ade8146` |
| 2026-12-13 | Package **0.4.3**. A citation can name a defined term in parentheses, so `17 U.S.C. § 101 ("created")` opens that heading. The word alone stays plain text. `ade8146` |
| 2026-12-14 | Package **0.4.4**. Reading notes live in a second-order folder under `sources/`: `historical`, `summary`, `definitional`, `speculative`, `continuous-feeds`, or `other-web-or-mail`. Section text stays in `sources/provisions/`. Ids are unchanged. `ade8146` |
| 2026-12-14 | `authority` on a source note is `definition`, `summary`, or `speculation`, most authoritative first. The Copyright Act, Circular 56A, and the Compendium use `definition`. The Copyright Alliance licenses note uses `summary`. `ade8146` |
| 2026-12-16 | Package **0.5.0**. Added changelog hook and stamp. `ade8146` |
| 2026-12-16 | Added the copies note. Updated the phonorecord note. `0021978` |
| 2026-12-16 | Added the fair use note. Updated the changelog to include commit ids on certain infringement actions note and 19 other notes. |
| 2026-12-19 | Added the subject matter of copyright: national origin note. Updated the u.s. copyright act of 1976 (as amended) note and 20 other notes. |
| 2026-12-19 | Added the the effect of transfers right and copyright in restored works notes. Updated the u.s. copyright act of 1976 (as amended) note. |
| 2026-12-19 | Updated vault sync to leave a provision note unchanged when its text matches. |
| 2026-12-20 | Updated changelog stamp to write commit ids only on note Changelog bullets. |
| 2026-12-20 | Added the ephemeral transmission right note. |
