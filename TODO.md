General TODO board:
---
**Organizational**
- Evaluate schema and types
    -  Add 'uses' and types of music to the type system
    - Evaluate 'enforcement level' type schema
    - Evaluate when 'music usage' is required in notes

**Code**
- Scaffold new notes with correct headings to maintain similar schema, according to ./templates
- Edges need to have a valid edge-type when being validated, make edge-types a strict enumerated data type
- When 'enforcement' and 'music-usage' has been scoped out, implement them as attributes in the schema
- Summarizing recent commits and major changes into 1 changelog item - once per day/editing session, very general updates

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

0.2.0 - IN PROGRESS
Implementation of music usage and action enforcement types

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
