General TODO board:
---
**Organizational**

- Spec out different/optional headers for specific types?
- How to organize laws/rights in other countries/global scope?
- How to stay on top of adding links to notes/doing it automatically as a hook?

**Code**
- Autocompleting flag options, like subject and use
- --subject and use arguments shouldn't need concept/* 

- Summarizing recent commits and major changes into 1 changelog item - once per day/editing session, very general updates (put it into a table rather than just text? make sure it's in order!)

- Have the option for second-order types to be optional for folders that don't need them, such as uses

**Adding information**

- Adding definitions and notes relate to the rights that copyright gives
    - [done] Section 106
    - Other sections

    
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

0.4.0 - DONE
Adding in a legal provision data type, and tools to search and sync files in that type

0.5.0 - PLANNED
Simplying the `vault new` command to streamline note creation for human users.

0.6.0 - PLANNED
Implementation of a vault changelog worker - a low parameter language model designed to read git diffs of the day or for a file, and summarize them into simple points on the change log to track changes in human readable formats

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
