# Music Industry Knowledge Base - SPECIFICATION

## Abstract Specification

This will be a database and visualization tool to understand the current state of the Music Industry and the various changes that are occuring.

It will seek to demystify all of the complex connections, legal regulations and implications of new rulings. All jargon or formal terms will have definitions that the layman can understand.

It will track these in a dedicated change-log, in addition to the general git history of this repository.
Items will be stored as markdown files, to be easily viewed and related in Obsidian, Canvases, and Mermaid.js, and later to be transformed into user-friendly and sharable tools via D3.js

Maintainance of this repository and it's tools will be done via compiling new updates into an inbox - retrieved from emails and RSS feeds.

It will be a repository of:

- types of entities
- types of regulators
- examples of entities
- examples of regulators
- types of money flows
- examples of specific rates
- types of case law
- types of regulations
- examples of case law
- examples of regulations
- examples of other news which affects the industry

It will contain visualizations of:

- general revenue flows
- general data flows
- specific regulatory relationships

On the implementation level, it should be deeply hierarchical, with all actions or items fitting into groups, which are part of smaller groups, untill we reach the level of individual.
It should maintain good design and abstraction principles, with each level referring to other things with the same abstraction level.

Data types and best practices interms of organziation should be followed to properly represent the manifold data and relations that occur between them.

---

## Data Types

### Entities

A general 'actor' in the system.

- company
- regulatory board
- people

etc.

#### Organizations

Regulators
Rights Holders
Labels
Publishers
Distributors
Digital Service Providers
Terrestrial Radio Providers
Web Radio Providers
Performance Rights Organizations
Equity Holders

#### Individuals

Musician
Songwriter
Producer
Engineers
Manager
Talent Agent
Brand Liason
Organization Employees
Organization Executives
Judges

### Actions

An action that one entity performs on or for another.
An action that one entity performs on an object.

#### Associative

x ___ y, where x and y are organizations or individuals which are associated with one another

- legally regulates
- manages
- contracts
- partners with

#### Possesive

x ___ y, where x is an organization or individual and y is a object.

- owns
- sells
- buys
- creates
- licences
- uses

### Objects

Individual things which exist in the world; and copies thereof.

#### Digital

Objects which chiefly consist of information; stored as files or other ways of structuring data.

- music recording files
- album covers
- associated album media
- social media posts

#### Physical

Objects which are chiefly material storages of information, which maybe digital or 'analog'.

- CD's
- Vinyls
- Posters

#### Ephemeral

- Performances

### Rights

Legal entitlements to money or control over objects. (Deal terms between parties are modeled in the **contractual network** and `actions/`, not as a separate rights sub-type.)

#### Monetary

Entitlements to money

- Performance royalties
- Mechanical royalities
- Master Recording royalties
- Syncronization royalties

- Artist advances
- Other artist fees

#### Executive

Entitlements to controlling usage of music

- Controlling first usage
- Right of distribution etc.

### Licenses

Documents or agreements designed to 'exploit' the various rights/entitlements an entity may have, or transferring those rights to another entity. Folder: `/licenses`. A musical license names one `subject` and one `use`. A non-musical license does not.

#### Musical

Licenses which deal with musical material only

#### Non-musical

Licenses which deal with non-musical subjects.

- An artist's image and likeness
- Etc.

### Regulations

Legal requirements which actors must follow - or face punishment.
Legal requirements which objects must follow - or face being changed.

#### Remunerative

Regulations which define the flow of money in the system.

#### Constrictive

Regulations which define actions in the system which are not permited.

### Standards

Conventions which govern the use of objects or activity of entities.

#### Metadata

#### Informational

Conventions which define how and what information is communicated

### Jargon

Words that describe other data that are not used in everyday speech. Includes 'legalese'.

### Uses 

Descriptions of the various ways music can be used.

### Reproduction

Ability to recreate the recording of a composition through technical means

or 

Ability to use the composition of the song to produce new master recordings 

### Performance

Ability to publically display the performance of a composition

or 

Ability to publically display the reproduction of a master recording

### Audiovisual

Ability to incorporate a recording into a piece of audiovisual media

or

Ability to use a composition as part of audio-visual media.

### Print publication

Ability to print sheet music of the composition of the song

## Other Data Types

### Numerical

Numbers which make regulations or exchange of objects and money concrete

#### Real

Strictly speaking, numbers adjusted for inflation - but numbers adjusted based on some index or proportion

#### Nominal

Numbers not adjusted for index - literal dollars, quantities etc.

#### Proportional

Percentages or portions of a clearly defined whole.

### Enforcement

Types that outline how decisions are enforced on the system

#### Negociated

A decision enscribed in a legally binding document that is created by and enforced by a non-regulatory entity

#### Required

A decision enscribed in a regulation that is created by a regulatory entity

#### Regular

A decision enscribed by common industry or social practice

#### Standard

A decision enscribed by a technical standard. The particular standard is a note under `standards/`. The action records only that the mediation is a standard.

---

## Networks

### Monetary Networks

A network describing the associations between financially envolved entitites and objects, along with the restrictions placed upon their exchanges.

### Regulatory Networks

A network describing the hierarchy which structures regulatory organizations and regulations they over see, along with the entities and objects they impact.

### Contractual Networks

A network describing contractual obligations placed on entities because of regulations or contracts which are typically negociated between entities.

### Interchange Networks

A network describing the interchange of information between entities required for the operation of commerce

---

## Modules

### Individual Search

A user searches for an individual item.

### Relational Search

A user searches for the relationship between multiple pieces of data, in various relationship types

### Network Visualization

A user can see how an individual network is structured.

### Hierarchical Visualization

A user can see how a larger entity contains other entities and their relations at different levels of organization.

### Historical Changes

A user can see the changes which have occured and have affected the current state of the system.

### Active Changes

A user can see the current regulations or changes which have not been fully decided, and thus do not concretely affect the current state, representing the possibility of future changes.

### Scheduled Changes

A user can see the regulations or changes that have been scheduled or decided will occur in the future, some of which are tentative and some of which are set by regulations.

### Regulatory Visualization

A user can see how behavior depends on regulation and how regulation depends on other regulation.

### Definition Search

A user can search for definitions of terms that are not used in everyday speech, and their usages.

--

## Data Sources

Reading notes live under `/sources`. `first-order` is `sources`. `second-order` is the folder, one per type below.

`authority` records how far a source note can be trusted. The values, most authoritative first, are `definition`, `summary`, and `speculation`. The same three values apply to every source type. `vault validate` rejects any other value. Provision notes under `sources/provisions/` are numbered units of an instrument and do not carry `authority`.

### Historical Sources

Folder: `/sources/historical`. Second-order: `historical`.

Authoritative books, legal proceedings and industry case studies.

- Case studies
- Legal notes
- Popular or common music business books

### Summary Sources

Folder: `/sources/summary`. Second-order: `summary`.

Online summaries of Historical or Definitional Sources

### Definitional Sources

Folder: `/sources/definitional`. Second-order: `definitional`.

Authoritiative definitions on jargon and other terms more generally.

### Speculative Sources

Folder: `/sources/speculative`. Second-order: `speculative`.

Non-Authoritiative sources which represent opinions, sentiments and other edge cases.

### Continuous Feeds

Folder: `/sources/continuous-feeds`. Second-order: `continuous-feeds`.

Information delivered by RSS or other such feeds

### Other Web or Mail Sources

Folder: `/sources/other-web-or-mail`. Second-order: `other-web-or-mail`.

Regulatory or Industry mailing lists/distribution of information

--

## Data Schema

### Individual Items

A concept which merits it's own place in the graph - representing a singular concept or example of an entity in a specific level of hierarchy

Notes should have YAML frontmatter to classify them:

- Including names which can be searched using natural langauge
- ID's to be managed and referenced programattically
- Properties which identify its nature, and it's current version

Including links to other entities in it's network or hierarchy.

Including a log of changes as information is updated or improved.

Importantly, each specific type should have it's own properties which make sense for that item:
Regulations having when they come into effect/or cease being in effect..
Scope of regulations..
Territory of operations for different entities etc..

### Categories

A grouping which represents a specific type of object or level of hierarchy.

Maintained as a set of nested folders.

Starting with first order data types:

/entities
/actions
/objects
/standards
/rights
/licenses
/uses
/regulations
/standards
/numbers
/enforcements
/jargon

And then entering in more specific types:

/entities
    /organizations
    /individuals
/actions
    /associative
    /possesive
/rights
    /monetary
    /executive
/licenses
    /musical
    /nonmusical
/uses
    /activity
/enforcements
    /mode

etc.

A use (folder `/uses`, second-order `activity`) lists which subjects that activity can attach to (`concept/composition`, `concept/sound-recording`, or both). A right, a musical license, or a license or payment action, names one `subject` and one `use`. A non-musical license does not. The industry name stays on the rights or license note. The activity stays on the use note.

Every action names one enforcement mode (`concept/negociated`, `concept/required`, `concept/regular`, or `concept/standard`). The contract, regulation, or technical standard that carries it stays a source or a related note.


## Representing Relationships

Relationships between notes which are mentioned for any reason in the note body are represented as Obsidian web links. This enables human reading and searching through related concepts like Wikipedia.

These links are also compiled into the 'related' YAML property - to represent those relationships another way, or to make them searchable in Obsidian Bases  + other tools.

Connections in various networks, rather than mere related topics are represented as "edges" with their own note.

These edges are compiled into "networks" in the [[../networks/]] folder. The nature of the edges and the direction of the relationship is formalized in the 'from' and 'to' and 'edge types'.

## Note Style Guide

Go for a clear and consise manner of speaking for the starts of sections, as a "bottom line up front" approach. As more nuance needs to be represented, the language should reflect that, and links should be provided.

Stay at one level of abstraction, unless providing an example and when in doubt, link it to a more specific note. 
Talking about the concept of a record label needn't discuss the vagaries of their licenses or negociations with artists, but linking it to a more specific note is good. If the concept is unfamiliar or confusing to the average non-expert, only then provide and link a specific example

Explanations should assume general knowledge of basic technology and principles of business, but aim to be as specific and rigorous in defining their eccentricities to those who are not familiar.

Whenever notes mention specific concepts which are important to it, simply writing it's name or any aliases will suffice - so `vault link` grabs them and turns them into wiki links.

Notes should use the definitions and terms provided in those linked notes. Only when a reasonable person could be confused between a common term and a legal/statuatory term, should there be a mention to both.

If a legal term is especially pervasive and not common, it should be mentioned (i.e CDs and vinyls as 'phonorecords')

When legal terms are used which do not have a commonsense definition, a link should be placed to a statuatory definition to them.

**Note to self:**
This means go on using normal words / words I've been using so far. But when done writing, check for any vagueness.