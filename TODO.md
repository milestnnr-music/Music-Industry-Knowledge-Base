General TODO board:
---
**Organizational**

- Clear up distinction between "RIGHTS" and the "LICENSES" that can be used to 'exploit' those rights
    - Separate named folders?
    - Separate data types?

- Make sure sources folder has separations between definitions
    - Add some type which is regular -- not definition or speculation, but something in between

- Spec out different/optional headers for specific types?

**Code**
- Vault validate should check that we have the right headers on every file
- A recursive link option - walk every file, let me know about which files have references to notes but don't have links, don't write or show diffs
- Summarizing recent commits and major changes into 1 changelog item - once per day/editing session, very general updates (put it into a table rather than just text? make sure it's in order!)
- Have the option for second-order types to be optional for folders that don't need them - sources or uses etc.
- Remove duplication in sources: second-order and authority

**Adding information**

- Adding definitions and notes relate to the rights that copyright gives
- Adding more definitions defining the central split between composition and recording
    - Citing statuatory splits
    - Citing more common sense definitions in Circular 56A

- Adding definitive/authoritative sources on legal definitions and typical licences and contracts
    - Appropriate case law
    - Other statutes like CFR

- Adding entities
    - Start with organizations
        - Rich definition with sources
    - Then some examples of each

- Adding types of licences of use and remuneration
    - Who is licensee/licensor

- Adding citations to legal definitions

- Adding relationships as 'edges', adding those edges to networks

- Adding graphing structure
	- All links in Obsidian graph view
	- Certain 'static' subsets in Mermaid
	- Full dynamic models later..

Dev Path
---

0.1.0 - DONE
General scaffolding and basic tools

0.2.0 - DONE
Uses name which copyrights they apply to. Rights notes and license or payment edges record `subject` and `use`. Edge types are a closed enum.

0.3.0 - DONE
Every action records one enforcement mode. Validate requires the field. New notes leave it for the author to fill in.

0.6.0 - INPROGRESS
Adding in a legal provision data type, and tools to search and sync files in that type

0.5.0 - PLANNED
Simplying the `vault new` command to streamline note creation for human users.

...


1.0.0 
Filled out major concepts + examples
Represented all basic or "timeless" connections + edges
Feels like a fully featured wiki


---

...



2.0.0
Living + static graphs
Continuous integration of new sources
Automated source, vault inbox management

---
