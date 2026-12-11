General TODO board:
---
**Organizational**
- Start canonicalizing terms
    - Making a distinction between strict legal definitions and common terms

- Make sure sources folder has separations between definitions
    - Add some type which is regular -- not definition or speculation, but something in between

**Code**
- Summarizing recent commits and major changes into 1 changelog item - once per day/editing session, very general updates (put it into a table rather than just text? make sure it's in order!)
- Have the option for second-order types to be optional for folders that don't need them - sources or uses etc.
- Remove duplication in sources: second-order and authority
- Someway to refer to statutes of laws in line? 
    - Either adding certain text as files in the vault and linking to them?

**Adding information**

- Fill out the uses and enforcement types more

- Adding definitions defining the central split between composition and recording

- Adding definitive/authoritative sources on legal definitions and typical licences and contracts
    - Appropriate sections of the Copyright Act of 76
    - Appropriate case law

- Adding entities
    - Start with organizations
        - Rich definition with sources
    - Then some examples of each

- Adding types of licences of use and remuneration
    - Who is licensee/licensor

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

0.3.1 - PLANNED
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
