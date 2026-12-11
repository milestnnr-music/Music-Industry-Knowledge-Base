General TODO board:
---
**Organizational**
- Evaluate schema and types
    - [done] Add 'uses' and types of music to the type system
    - [done] Evaluate 'enforcement level' type schema
    - [done] Evaluate when 'music usage' is required in notes

**Code**
- [done] Scaffold new notes with correct headings from ./templates (`vault new`)
- [done] Edges need to have a valid edge-type when being validated, make edge-types a strict enumerated data type
- [done] Music usage (`subject`, `use`, `sides`) is required on rights notes and on license or payment edges
- [done] Every edge records `enforcement` (`negociated`, `required`, `regular`, or `standard`). `vault validate` requires it. `vault new` does not ask for it.
- Summarizing recent commits and major changes into 1 changelog item - once per day/editing session, very general updates
- Have the option for second-order types to be optional for folders that don't need them - sources or uses etc.
- Remove duplication in sources: second-order and authority

**Adding information**

- Adding entities
    - Start with organizations
        - Rich definition with sources
    - Then some examples of each

- Adding types of licences of use and remuneration
    - Who is licensee/licensor

- Adding definitions defining the central split between composition and recording

- Adding definitive/authoritative sources on legal definitions and typical licences and contracts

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
