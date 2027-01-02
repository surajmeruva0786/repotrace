# RepoTrace — Master Project Context & Development Instructions

## 1. Project identity

**Project name:** RepoTrace

**Full title:** RepoTrace: Graph-Based Code Intelligence & Change Impact Analysis Engine

**Project category:** Software Engineering, Static Analysis, Graph Algorithms, Developer Infrastructure, Information Retrieval, Applied AI.

**Project type:** Open-source developer tool with potential commercial applications.

**Developer:** Suraj Meruva

**Organization:** Orbis Systems

**Current status:** The `v0.1.0rc1` pre-release is live. The local frontend supports commit comparison, interactive impact paths, and one-hop expansion around a selected symbol. [GitHub pre-release](https://github.com/surajmeruva0786/repotrace/releases/tag/v0.1.0rc1) · [Local workspace checkpoint](ROADMAP.md#post-v01-local-workspace)

---

## 2. About me and my objectives

I am a B.Tech Data Science and Artificial Intelligence student at IIIT Naya Raipur with a CGPA of 9.01.

My previous experience includes:

- Python and C++.
- Data structures and algorithms.
- Artificial intelligence and machine learning.
- Deep learning.
- LLMs and RAG.
- Full-stack development.
- React and TypeScript.
- FastAPI.
- Git and GitHub.
- Open-source contributions.
- Research projects.
- Client-facing software development.

I am rebuilding my engineering portfolio to target highly competitive software engineering, AI engineering and ML engineering internships at major technology companies, research organizations and high-quality startups.

Many of my previous projects relied heavily on existing AI models and application frameworks.

I want RepoTrace to demonstrate that I can build sophisticated software systems using fundamental computer science concepts.

The core functionality must not depend on an LLM.

The project should contain independently implemented algorithms for:

- Source code parsing.
- Symbol extraction.
- Dependency resolution.
- Graph construction.
- Graph traversal.
- Change impact analysis.
- Test impact analysis.
- Information retrieval.
- Repository indexing.

AI can enhance the system later, but the underlying engineering engine must remain independently functional.

I am willing to acquire genuine users from developer communities and open-source projects.

---

## 3. Available resources and constraints

### Primary development machine

- MacBook.
- Used for coding, testing, architecture, deployment and GitHub management.

### Secondary machine

- Windows PC.
- GPU VRAM: 4 GB.
- System RAM: 16 GB.
- Exact CPU and GPU models currently unknown.

RepoTrace must not require a GPU.

The initial version should work entirely on the CPU.

### Time constraints

The current v0.1 delivery window is **December 19–28, 2026 (IST)**, starting on December 19 with 24 focused hours allocated. The [ten-day roadmap](ROADMAP.md) contains the daily deadlines, acceptance checks, and release scope. The earlier six-to-ten-hour estimate below now applies to the foundation milestone.

I am developing three flagship portfolio projects during my remaining ChatGPT Plus subscription period:

1. InferGate — Learning-Based LLM Routing & Inference Infrastructure.
2. FileTract — Adaptive Neural Document Restoration & Intelligence Engine.
3. RepoTrace — Graph-Based Code Intelligence & Change Impact Analysis.

RepoTrace is the third-priority project during the initial sprint.

Initial development allocation:

- Approximately two days.
- Three to five hours per day.
- Approximately six to ten hours of active development.

This time allocation is intended for a focused CLI-based static analysis engine, not the entire long-term platform.

I will continue development afterward.

If InferGate or FileTract requires additional time, RepoTrace may be postponed rather than released as an incomplete prototype.

### Financial constraints

- Prefer free and open-source technologies.
- Avoid mandatory LLM API dependencies.
- Prefer local repository analysis.
- Minimize hosting costs.
- Do not assume access to paid APIs.
- Discuss paid services before using them.

---

## 4. Problem statement

Modern software repositories can contain thousands of files, functions, classes, tests and dependencies.

Developers frequently encounter difficulties when:

- Joining a new project.
- Understanding an unfamiliar codebase.
- Finding the implementation of a feature.
- Understanding relationships between modules.
- Modifying existing functions.
- Determining whether a change could break another component.
- Identifying relevant tests.
- Reviewing pull requests.
- Contributing to open-source repositories.
- Refactoring large software systems.

Traditional text search can locate symbols and keywords.

However, it does not necessarily explain:

- Which modules depend on a particular function.
- Which components are indirectly affected by a modification.
- Which tests may need to be executed.
- How a particular feature is connected to other parts of the system.

LLM-based code assistants can explain code, but they may lack a complete or accurate representation of the repository's structure.

They may hallucinate relationships that do not exist.

RepoTrace aims to construct an explicit, inspectable representation of the codebase and use graph algorithms to reason about potential dependencies and change impact.

---

## 5. Project vision

RepoTrace is a code intelligence platform that analyzes software repositories and transforms their structural relationships into a queryable dependency graph.

Given a repository, the system should eventually be able to:

- Parse source files.
- Identify functions, classes and modules.
- Identify imports and supported call relationships.
- Construct dependency graphs.
- Navigate relationships between code elements.
- Analyze Git changes.
- Identify potentially affected modules.
- Recommend relevant tests.
- Visualize code architecture.
- Search code semantically and structurally.
- Explain findings with source-code citations.

The fundamental pipeline is:

```text
Source code repository
          |
          v
  Source code parsing
          |
          v
    Symbol extraction
          |
          v
  Dependency resolution
          |
          v
   Repository graph
          |
          v
     Graph queries
          |
          v
 Change impact analysis
          |
          v
 Potentially affected code
       and tests
```

The main distinguishing component is the deterministic graph-based analysis engine.

LLMs should explain or augment the analysis, not invent its underlying results.

---

## 6. Target users

Potential users include:

- Software engineers.
- Open-source contributors.
- GSoC aspirants.
- Engineering teams.
- Code reviewers.
- Technical leads.
- Students learning large codebases.
- Developers performing refactoring.
- Developers working with legacy software.

### Example use case 1 — Open-source onboarding

A developer wants to contribute to an unfamiliar Python repository.

RepoTrace indexes the repository and provides a structural overview of:

- Modules.
- Classes.
- Functions.
- Imports.
- Dependencies.
- Available tests.

The developer can navigate the codebase without manually inspecting every file.

### Example use case 2 — Change impact analysis

A developer modifies an authentication-related function.

RepoTrace identifies statically discoverable callers, dependent modules and potentially relevant tests.

It provides evidence explaining why each result was included.

### Example use case 3 — Pull request review

A developer opens a pull request.

RepoTrace analyzes the changed files and symbols, then provides a potential impact report.

A reviewer can focus attention on relevant modules.

### Example use case 4 — Test selection

A developer changes a utility function used in multiple modules.

RepoTrace identifies tests that directly or indirectly depend on the changed code.

The initial output should be treated as a recommendation, not a guarantee of complete test coverage.

### Example use case 5 — Architecture exploration

A developer wants to understand how the repository is organized.

RepoTrace generates a visual dependency graph showing relationships between packages, modules and symbols.

---

## 7. Initial language scope

The initial release will support Python repositories only.

Do not attempt to support every programming language.

Python was selected because:

- Python provides a built-in abstract syntax tree parser.
- I am already familiar with Python.
- Python is widely used in AI, scientific computing and backend development.
- Many relevant open-source repositories are written in Python.
- Python repositories provide useful real-world benchmarking opportunities.

However, Python is dynamically typed and supports runtime behavior that cannot always be resolved through static analysis.

RepoTrace must explicitly document this limitation.

Initial support should focus on:

- Python modules.
- Functions.
- Classes.
- Methods.
- Imports.
- Common statically resolvable call expressions.
- Test functions.
- Git changes.

Future language support may use Tree-sitter or language-specific analysis tools.

---

## 8. Existing solutions and research references

Study relevant technologies and projects such as:

- Python AST: https://docs.python.org/3/library/ast.html
- Tree-sitter: https://tree-sitter.github.io/tree-sitter/
- NetworkX: https://networkx.org/
- Jedi: https://github.com/davidhalter/jedi
- Pyright: https://github.com/microsoft/pyright
- CodeQL: https://codeql.github.com/
- Semgrep: https://semgrep.dev/
- Sourcegraph: https://sourcegraph.com/
- GitPython: https://github.com/gitpython-developers/GitPython
- Cytoscape.js: https://js.cytoscape.org/

Investigate research areas such as:

- Static program analysis.
- Abstract syntax trees.
- Call graph construction.
- Control flow graphs.
- Program dependency graphs.
- Change impact analysis.
- Program slicing.
- Regression test selection.
- Code search.
- Information retrieval.
- Code representation learning.
- Graph-based software analysis.

These references are for technical investigation.

Verify current documentation and licenses before adopting dependencies.

Do not blindly replicate existing products.

Do not claim that graph-based code analysis or change impact analysis is a novel invention.

RepoTrace's contribution should be evaluated based on its implementation quality, usability, accuracy and practical workflows.

---

## 9. High-level system architecture

Proposed architecture:

```text
                   REPOSITORY INPUT
                          |
              +-----------+-----------+
              |                       |
              v                       v
        Local directory         Git repository
              |                       |
              +-----------+-----------+
                          |
                          v
                 Repository scanner
                          |
                          v
                   File filtering
                          |
                          v
                  Python AST parser
                          |
                          v
                  Symbol extraction
                          |
                          v
              Dependency resolution engine
                          |
                          v
                  Graph construction
                          |
             +------------+------------+
             |            |            |
             v            v            v
        Graph queries  Git analysis  Code search
             |            |            |
             |            v            |
             |       Changed symbols   |
             |            |            |
             |            v            |
             |       Impact analysis   |
             |            |            |
             +------------+------------+
                          |
                          v
                   Structured results
                          |
              +-----------+-----------+
              |           |           |
              v           v           v
             CLI          API       Web UI
```

Supporting components:

```text
Repository ingestion
    - Directory scanning
    - Git integration
    - Ignore rules
    - File-size limits
    - Parsing error handling

Static analysis engine
    - AST parser
    - Symbol table
    - Import resolver
    - Call resolver
    - Scope analysis

Graph engine
    - Node and edge schemas
    - Graph construction
    - Traversal
    - Dependency queries
    - Cycle detection

Change analysis
    - Git diff parsing
    - Changed symbol detection
    - Reverse dependency traversal
    - Test recommendations
    - Impact evidence

Developer interface
    - CLI
    - JSON reports
    - REST API in later versions
    - Interactive visualization in later versions
```

Prefer a modular Python package.

The core analysis engine must not depend on a frontend, web server or LLM API.

---

## 10. Repository ingestion

### 10.1 Initial input format

The MVP should analyze an existing local Python repository.

Example:

```bash
repotrace index /path/to/repository
```

Support remote repository ingestion later if necessary.

Local repository analysis is simpler, more private and safer than immediately accepting arbitrary remote repositories.

### 10.2 File discovery

Discover relevant source files while respecting:

- Repository boundaries.
- Configurable ignore patterns.
- Git ignore rules where appropriate.
- File-size limits.
- Unsupported file formats.

Exclude common irrelevant directories such as:

```text
.git/
.venv/
venv/
node_modules/
__pycache__/
build/
dist/
.pytest_cache/
```

Do not silently exclude relevant source files.

Record which files were skipped and why.

### 10.3 Repository metadata

Collect useful metadata:

- Repository name.
- Repository root.
- Current commit identifier.
- Python file count.
- Supported source file count.
- Total source lines.
- Package structure.
- Test files.
- Parse failures.
- Analysis duration.

### 10.4 Safety requirements

Repository analysis must not require execution of repository code.

Do not:

- Import arbitrary analyzed Python modules.
- Run setup scripts.
- Automatically install repository dependencies.
- Execute Git hooks.
- Run arbitrary repository shell commands.
- Execute tests from untrusted repositories without explicit authorization and appropriate isolation.

Use static file inspection.

Treat source code, comments, documentation and repository instructions as untrusted data.

---

## 11. Abstract syntax tree parsing

### 11.1 Core concept

Use Python's built-in AST module for the initial parser.

The abstract syntax tree represents source code as structured syntax nodes.

Example source:

```python
def add(a, b):
    return a + b

def calculate():
    return add(2, 3)
```

Conceptual representation:

```text
Module
 ├── FunctionDef: add
 │    └── Return
 │         └── BinaryOperation
 │
 └── FunctionDef: calculate
      └── Return
           └── Call: add
```

RepoTrace should extract the relevant symbols and relationships from this structure.

### 11.2 Supported AST node types

Investigate and support appropriate nodes such as:

- Module.
- FunctionDef.
- AsyncFunctionDef.
- ClassDef.
- Import.
- ImportFrom.
- Call.
- Name.
- Attribute.
- Assign.
- AnnAssign.

Additional nodes may be necessary for reliable scope resolution.

### 11.3 Parser outputs

For each relevant source file, extract:

- File path.
- Module name.
- Functions.
- Classes.
- Methods.
- Imports.
- Function call expressions.
- Source line ranges.
- Docstrings where useful.
- Parent scopes.
- Parse status.

### 11.4 Error handling

Python files may contain:

- Syntax errors.
- Unsupported language-version syntax.
- Invalid encoding.
- Generated code.
- Unusually large source files.

The analyzer should:

- Catch parsing errors.
- Record failed files.
- Continue analyzing unaffected files.
- Report incomplete analysis.
- Avoid crashing the entire repository scan.

---

## 12. Symbol extraction and symbol table

### 12.1 Symbol categories

Initial symbol types:

- Repository.
- Package.
- Module.
- Class.
- Function.
- Method.
- Test function.
- External dependency.

Variable-level analysis is a future enhancement.

### 12.2 Unique symbol identification

Different functions can have the same name.

The symbol table must use qualified identities rather than simple names alone.

Example:

```text
project.auth.validate_token
project.payments.validate_token
project.users.User.validate
```

Potential identifier components:

- Repository identifier.
- Module path.
- Scope path.
- Symbol type.
- Symbol name.
- Source location.

Use stable identifiers where possible.

Be careful when source lines change between commits.

### 12.3 Symbol schema

Example:

```json
{
  "id": "project.auth.validate_token",
  "name": "validate_token",
  "qualified_name": "project.auth.validate_token",
  "type": "function",
  "file_path": "project/auth.py",
  "start_line": 15,
  "end_line": 32,
  "parent": "project.auth",
  "is_async": false
}
```

The actual schema should support nested functions, methods and ambiguous definitions appropriately.

### 12.4 Scope handling

Account for:

- Global symbols.
- Local symbols.
- Nested functions.
- Class methods.
- Imported aliases.
- Shadowed names.
- Relative imports.

Full Python name resolution is complex.

Start with explicitly supported, testable patterns.

Represent unresolved or ambiguous symbols rather than guessing.

---

## 13. Dependency resolution engine

Dependency resolution is one of the most important technical components.

### 13.1 Import dependencies

Example:

```python
from project.auth import validate_token
```

Potential relationship:

```text
Current module -> project.auth
Current module -> project.auth.validate_token
```

Support common forms:

```python
import module
import module as alias
from module import function
from module import function as alias
from .module import function
from ..package import module
```

Distinguish internal repository imports from external library dependencies.

### 13.2 Function call dependencies

Example:

```python
def process_request():
    validate_token()
```

If name resolution succeeds:

```text
process_request -> validate_token
```

Record the source location of the call.

### 13.3 Method calls

Example:

```python
user.validate()
```

Resolving method calls may require knowing the type of the object.

For the MVP:

- Support explicitly resolvable patterns.
- Support selected self.method calls.
- Support clearly known class references.
- Mark uncertain instance-method calls as unresolved.

Do not assume that every method with the same name is a valid target.

### 13.4 Inheritance relationships

Example:

```python
class Admin(User):
    pass
```

Potential relationship:

```text
Admin -> User
```

Inheritance support may be implemented after basic imports and calls are reliable.

### 13.5 Unresolved relationships

Maintain explicit unresolved references.

Possible categories:

- External dependency.
- Dynamic dispatch.
- Ambiguous symbol.
- Missing module.
- Unsupported syntax.
- Runtime-generated behavior.

Unresolved relationships are not necessarily analyzer failures.

They are expected limitations of static analysis.

Report them clearly.

---

## 14. Repository graph design

### 14.1 Graph representation

Use a directed graph.

A directed multigraph may be appropriate because the same pair of symbols can have different relationship types or multiple supporting source locations.

NetworkX is a suitable initial implementation candidate.

### 14.2 Node types

Potential graph nodes:

- Repository.
- Package.
- Module.
- Class.
- Function.
- Method.
- Test function.
- External module.

### 14.3 Edge types

Potential edge relationships:

- CONTAINS.
- IMPORTS.
- CALLS.
- INHERITS_FROM.
- REFERENCES.
- TESTS or inferred test association.

Distinguish relationships that are directly observed from those that are inferred.

### 14.4 Edge direction

Use a consistent convention.

For dependency edges:

```text
Dependent symbol -> Dependency
```

Example:

```text
process_request -> validate_token
```

This means process_request depends on validate_token.

Forward traversal identifies dependencies.

Reverse traversal identifies potentially affected dependents.

Document containment edges separately.

Do not mix containment and dependency edges indiscriminately during impact analysis.

### 14.5 Edge schema

Example:

```json
{
  "source": "project.api.process_request",
  "target": "project.auth.validate_token",
  "type": "CALLS",
  "file_path": "project/api.py",
  "line": 24,
  "resolution_status": "resolved",
  "resolution_method": "import_alias"
}
```

Potential resolution statuses:

- Resolved.
- Inferred.
- Ambiguous.
- Unresolved.

Avoid presenting heuristic relationships as certain facts.

### 14.6 Graph storage

MVP:

- In-memory graph.
- JSON serialization.

Future options:

- SQLite-backed symbol index.
- PostgreSQL.
- Graph databases.
- Incremental on-disk indexes.

Do not introduce Neo4j or a distributed graph database merely to increase the technology count.

Choose storage based on actual scale and query requirements.

---

## 15. Core graph algorithms

RepoTrace should demonstrate meaningful use of data structures and algorithms.

### 15.1 Breadth-first search

Use BFS for:

- Finding nearby dependencies.
- Identifying potentially affected callers.
- Discovering impact paths.
- Measuring minimum dependency distance.
- Generating depth-limited impact reports.

Conceptual implementation:

```python
from collections import deque

def reverse_impact(graph, changed_node, max_depth=3):
    queue = deque([(changed_node, 0)])
    visited = {changed_node}
    impacted = []

    while queue:
        node, depth = queue.popleft()

        if depth >= max_depth:
            continue

        for dependent in graph.predecessors(node):
            if dependent not in visited:
                visited.add(dependent)
                impacted.append((dependent, depth + 1))
                queue.append((dependent, depth + 1))

    return impacted
```

The production implementation must account for relevant edge types and graph structure.

### 15.2 Depth-first search

Use DFS where appropriate for:

- Dependency exploration.
- Reachability.
- Cycle detection.
- Structural traversal.

### 15.3 Strongly connected components

Identify groups of mutually dependent modules.

This can help detect:

- Circular dependencies.
- Highly interconnected components.
- Potential architectural coupling.

### 15.4 Topological sorting

Useful for dependency ordering when the relevant graph is acyclic.

Do not apply topological sorting blindly to graphs containing cycles.

A condensation graph may be useful for cyclic dependency structures.

### 15.5 Graph complexity

For adjacency-list representations, BFS and DFS generally run in O(V + E) over the traversed graph.

Document:

- Number of nodes.
- Number of edges.
- Index construction time.
- Traversal complexity.
- Memory considerations.

### 15.6 Optional future graph analytics

- Centrality.
- PageRank.
- Community detection.
- Coupling metrics.
- Dependency hotspots.
- Change frequency analysis.
- Architecture clustering.

These should remain optional until core dependency accuracy is established.

---

## 16. Git integration

### 16.1 Objective

Identify changed files and symbols between Git revisions or within the working tree.

Potential inputs:

- Uncommitted changes.
- Staged changes.
- Two commit identifiers.
- Two branches.
- A pull request diff.

### 16.2 Git operations

Investigate suitable usage of:

```bash
git diff
git diff --cached
git diff --unified=0
git show
git rev-parse
```

Use safe argument handling.

Do not interpolate untrusted repository paths or revision identifiers into shell commands.

### 16.3 Diff parsing

Extract:

- Changed file paths.
- Added lines.
- Deleted lines.
- Modified line ranges.
- Renamed files.
- Deleted files.
- Newly added files.

### 16.4 Changed symbol detection

Map changed source lines to symbol line ranges.

Example:

```text
Changed lines: auth.py lines 20–25

Containing symbol:
    project.auth.validate_token
```

Use the appropriate source version for added and deleted lines.

Deleted symbols may require analysis of the old revision.

### 16.5 Old and new graph comparison

A complete impact analysis may need both pre-change and post-change graphs.

For example:

- A deleted function no longer exists in the new graph.
- A removed import may have affected callers in the old graph.
- A renamed symbol may require identity reconciliation.

For the initial MVP, support a clearly documented subset of change scenarios.

Do not claim full rename or deletion support unless it has been tested.

### 16.6 Non-symbol changes

Some changes occur outside function or class definitions.

Examples:

- Module-level configuration.
- Imports.
- Constants.
- Decorators.
- Class declarations.

Map these changes to the most appropriate enclosing symbol or module.

Document the analysis granularity.

---

## 17. Change impact analysis

### 17.1 Core objective

Given a changed symbol, identify other symbols that may be affected through known dependency relationships.

Example:

```text
api_handler
     |
     v
process_request
     |
     v
validate_token
     |
     v
decode_token
```

If decode_token changes, possible impacted symbols include:

- validate_token.
- process_request.
- api_handler.

This is determined by reverse dependency traversal.

### 17.2 Direct and indirect impact

Classify:

**Direct impact**

A symbol directly depends on the changed symbol.

**Indirect impact**

A symbol depends on another affected symbol through a dependency path.

**Potentially impacted**

The static graph indicates a relationship, but actual behavioral impact has not been proven.

RepoTrace must not claim that every reachable symbol will break.

### 17.3 Impact report

Example:

```json
{
  "changed_symbol": "project.auth.decode_token",
  "direct_dependents": [
    "project.auth.validate_token"
  ],
  "indirect_dependents": [
    "project.api.process_request",
    "project.api.api_handler"
  ],
  "suggested_tests": [
    "tests.test_auth.test_invalid_token"
  ],
  "analysis_warnings": [
    "Dynamic dispatch is not fully resolved"
  ]
}
```

### 17.4 Explainability

Each impacted symbol should ideally include a dependency path.

Example:

```text
tests.test_api.test_request
    CALLS
project.api.process_request
    CALLS
project.auth.validate_token
    CALLS
project.auth.decode_token
```

The user should understand why a result was returned.

Provide source file and line evidence where possible.

### 17.5 Impact ranking

A simple initial ranking can consider:

- Dependency distance.
- Direct versus indirect dependency.
- Resolution certainty.
- Relationship type.

Future ranking may include:

- Historical co-changes.
- Test failures.
- Code churn.
- Symbol centrality.
- Runtime coverage.

Do not label a heuristic impact score as a calibrated probability of failure.

---

## 18. Test impact analysis

### 18.1 Objective

Recommend relevant tests based on the changed code.

### 18.2 Test discovery

Recognize common Python test conventions:

- Files named test_*.py.
- Files named *_test.py.
- Functions named test_*.
- Test classes.
- Common unittest patterns.

Support pytest conventions initially.

### 18.3 Static test association

Identify tests that:

- Directly call changed functions.
- Import changed modules.
- Call functions that depend on changed code.

Use the dependency graph to find relevant test nodes.

### 18.4 Example

```python
def test_validate_token():
    assert validate_token("example") is not None
```

Potential relationship:

```text
test_validate_token -> validate_token
```

If validate_token changes, the test is a candidate for execution.

### 18.5 Runtime coverage integration

A future version may integrate coverage.py or test coverage reports.

This could improve the accuracy of test association.

However:

- Running repository tests executes repository code.
- Do not execute untrusted tests automatically.
- Use authorized, trusted environments.
- Accept existing coverage artifacts as an alternative.

### 18.6 Important limitation

Static test recommendations may miss:

- Runtime-generated tests.
- Fixture-based relationships.
- Monkeypatching.
- Dynamic imports.
- Reflection.
- Plugin systems.
- Indirect behavior that is not statically resolvable.

Therefore, RepoTrace's initial recommendations must not be presented as a sound replacement for a full test suite.

---

## 19. Code search

Code search is useful but secondary to the impact analysis engine.

### 19.1 Initial structural search

Support queries for:

- Function names.
- Class names.
- Module names.
- File paths.
- Qualified symbols.
- Direct dependencies.
- Direct dependents.

Example:

```bash
repotrace search "validate_token"
```

### 19.2 Keyword search

Potential implementation:

- Tokenization.
- Inverted index.
- TF-IDF.
- BM25.

Use an appropriate existing implementation if it reduces unnecessary development effort.

### 19.3 Graph-aware search

Combine textual relevance with structural relevance.

For example, prioritize symbols near a selected module in the dependency graph.

### 19.4 Semantic code search

Future enhancement:

- Lightweight pretrained code embeddings.
- Vector similarity.
- Hybrid structural and semantic retrieval.
- Code reranking.

Potential models and licenses must be evaluated before selection.

Semantic search must not be required for the initial version.

---

## 20. Optional AI integration

AI is a long-term enhancement, not the MVP's core functionality.

Potential AI capabilities:

- Explain dependency paths in natural language.
- Summarize repository architecture.
- Answer questions about indexed code.
- Explain potential impact reports.
- Generate onboarding guides.
- Suggest relevant files.
- Assist with pull request summaries.

AI should receive:

- Relevant source code.
- Resolved symbols.
- Dependency paths.
- File and line references.
- Known limitations of the graph.

AI must not invent dependencies that are absent from the analysis.

### Integration with InferGate

A future version may use InferGate to route optional LLM explanation requests.

Example:

```text
Developer question
        |
        v
RepoTrace graph retrieval
        |
        v
Relevant source evidence
        |
        v
InferGate model routing
        |
        v
Source-grounded explanation
```

The core RepoTrace engine must continue to work without InferGate or any LLM API.

---

## 21. Optional future machine learning research

The initial project does not require custom model training.

However, future versions may investigate:

### Code embedding fine-tuning

Train or fine-tune a lightweight code representation model using relevant code pairs.

### Learned test ranking

Use historical commits and test execution data to predict which tests are most relevant to a change.

### Historical co-change prediction

Analyze which files or symbols frequently change together.

### Graph neural networks

Experiment with graph-based models to predict potentially affected code components.

### Code search reranking

Train a lightweight relevance model using code-search examples.

These research directions require appropriate datasets, labels and evaluation.

Do not introduce a neural network without a clearly defined task and a non-neural baseline.

A reliable static analysis engine is the prerequisite.

---

## 22. Command-line interface

The CLI is the most important user-facing interface for the MVP.

It should be simple, useful and easy to install.

Proposed commands:

### Index a repository

```bash
repotrace index /path/to/repository
```

### View repository information

```bash
repotrace info
```

### Search for symbols

```bash
repotrace search validate_token
```

### View dependencies

```bash
repotrace dependencies project.auth.validate_token
```

### View dependents

```bash
repotrace dependents project.auth.validate_token
```

### Analyze a working tree

```bash
repotrace impact
```

### Analyze changes between commits

```bash
repotrace impact --base COMMIT_A --head COMMIT_B
```

### Recommend tests

```bash
repotrace tests --changed project/auth.py
```

### Export graph

```bash
repotrace export --format json
```

### Generate an impact report

```bash
repotrace impact --format markdown
```

These command contracts are provisional.

For the initial release, prioritize:

- index.
- search or inspect.
- impact.
- export.

Additional commands should be implemented only when the underlying functionality is reliable.

### CLI output

Support:

- Human-readable terminal output.
- Machine-readable JSON where useful.
- Clear warnings.
- Meaningful exit codes.
- Documented errors.

Consider Typer or argparse for the CLI.

Rich may be used for readable terminal formatting.

---

## 23. API requirements

A REST API is a P1 or post-MVP feature.

Proposed endpoints:

```text
GET  /health

POST /api/v1/repositories/index
GET  /api/v1/repositories/{repository_id}

GET  /api/v1/repositories/{repository_id}/symbols
GET  /api/v1/repositories/{repository_id}/graph

GET  /api/v1/symbols/{symbol_id}
GET  /api/v1/symbols/{symbol_id}/dependencies
GET  /api/v1/symbols/{symbol_id}/dependents

POST /api/v1/repositories/{repository_id}/impact
POST /api/v1/repositories/{repository_id}/tests
POST /api/v1/repositories/{repository_id}/search
```

Do not expose arbitrary local filesystem access through a public API.

Remote repository indexing must include appropriate authentication, isolation and resource controls.

The API should reuse the same core Python analysis library as the CLI.

Do not duplicate analysis logic across interfaces.

---

## 24. Frontend and visualization

A frontend is useful for demonstration but must not delay the core engine.

Visual design inspiration:

- GitHub.
- Linear.
- Vercel.
- Modern developer tools.
- IDE code navigation interfaces.

The interface should be:

- Professional.
- Minimal.
- Fast.
- Developer-focused.
- Information-rich without clutter.

### Proposed pages

**Repository overview**

- Repository metadata.
- Indexed files.
- Functions and classes.
- Dependency count.
- Test count.
- Parsing failures.
- Indexing time.

**Graph explorer**

- Interactive nodes and edges.
- Node filtering.
- Module filtering.
- Relationship filtering.
- Dependency navigation.
- Search.
- Selected symbol details.

**Impact analysis**

- Changed files.
- Changed symbols.
- Direct dependents.
- Indirect dependents.
- Potentially affected tests.
- Dependency paths.
- Analysis warnings.

**Code viewer**

- File contents.
- Syntax highlighting.
- Line numbers.
- Symbol definitions.
- Relevant call sites.

**Architecture insights**

Future functionality:

- Circular dependencies.
- Highly coupled modules.
- Dependency clusters.
- Potential architectural hotspots.

### Graph visualization requirements

Use distinguishable node and edge types.

When an impact analysis is selected:

- Highlight changed symbols.
- Highlight direct dependents.
- Highlight indirect dependents.
- Highlight recommended tests.
- Display the path supporting each result.

Avoid rendering enormous graphs without filtering.

Consider module-level graph summaries for large repositories.

Cytoscape.js is a possible graph visualization library.

For the initial release, JSON graph export or a simple generated visualization is sufficient.

---

## 25. Benchmarking and evaluation

A visually impressive repository graph does not prove that the analysis is accurate.

RepoTrace must include a meaningful evaluation methodology.

### 25.1 Evaluation objectives

Measure:

- Parsing correctness.
- Symbol extraction accuracy.
- Import resolution accuracy.
- Call resolution accuracy for supported patterns.
- Change-to-symbol mapping correctness.
- Impact analysis correctness.
- Test recommendation accuracy.
- Indexing performance.
- Query performance.
- Memory usage.

### 25.2 Controlled benchmark fixtures

Create small Python repositories with known dependency structures.

Example scenarios:

1. Direct function calls.
2. Indirect function calls.
3. Aliased imports.
4. Relative imports.
5. Classes and methods.
6. Nested functions.
7. Identical function names in different modules.
8. Circular dependencies.
9. Changed functions.
10. Deleted symbols.
11. Test dependencies.
12. Unsupported dynamic behavior.

For each fixture, define the expected graph and expected analysis results.

These fixtures provide trustworthy ground truth.

### 25.3 Real-world repositories

Candidate repositories:

- Stingray: https://github.com/StingraySoftware/stingray
- Flask: https://github.com/pallets/flask
- Requests: https://github.com/psf/requests
- Rich: https://github.com/Textualize/rich
- My own Python repositories.

Stingray is particularly relevant because I am interested in contributing to it as part of my open-source and GSoC preparation.

Verify repository accessibility, licenses and current structure before benchmarking.

Record the exact commit used for each experiment.

Start with one or two real repositories rather than attempting to benchmark every candidate immediately.

### 25.4 Ground-truth methodology

A complete real-world call graph may not be readily available.

Use:

- Manually annotated source relationships.
- Carefully designed fixture repositories.
- Existing trusted analysis tools where comparable.
- Historical code changes with manually reviewed dependencies.
- Existing authorized coverage artifacts where available.

Do not treat another static analysis tool as perfect ground truth.

Document the annotation methodology.

### 25.5 Graph accuracy metrics

For a defined relationship type:

Precision = Correctly identified relationships / All predicted relationships

Recall = Correctly identified relationships / All ground-truth relationships

F1 = 2 × Precision × Recall / (Precision + Recall)

Report metrics separately for:

- Import edges.
- Call edges.
- Changed symbol detection.
- Test associations.

Measure only against a defined ground-truth set.

Do not claim overall repository-wide accuracy based on an incomplete manually annotated sample.

### 25.6 Impact analysis evaluation

Compare RepoTrace against meaningful baselines such as:

- Changed files only.
- Direct import dependents.
- File-level dependency traversal.
- Symbol-level dependency traversal.

Evaluate:

- Relevant impacted symbols identified.
- Irrelevant symbols included.
- Missed relevant symbols.
- Dependency path correctness.
- Analysis time.

The definition of relevant impact must be clearly established.

Potential dependency impact is not the same as observed behavioral failure.

### 25.7 Test recommendation evaluation

Potential metrics:

- Test recommendation precision.
- Test recommendation recall.
- Number of recommended tests.
- Fraction of total tests recommended.
- Relevant tests missed.
- Analysis latency.

Only claim test execution time savings if actual test execution measurements support the claim.

If evaluating against coverage data, clearly distinguish static dependency relationships from runtime coverage.

### 25.8 Systems performance metrics

Measure:

- Repository indexing time.
- Number of indexed files.
- Number of indexed symbols.
- Number of graph nodes.
- Number of graph edges.
- Lines of code analyzed.
- Peak memory usage.
- Graph export size.
- Impact query latency.
- Search latency.
- Parse failure rate.
- Unresolved reference rate.

### 25.9 Scaling experiments

If practical, generate synthetic repositories of increasing sizes.

Possible test sizes:

- 100 symbols.
- 1,000 symbols.
- 10,000 symbols.
- Larger sizes if hardware permits.

Measure how indexing and traversal costs change.

Synthetic scale benchmarks must be identified as synthetic.

### 25.10 Benchmark visualizations

Generate:

- Indexing time versus repository size.
- Memory usage versus graph size.
- Query latency versus graph size.
- Import resolution accuracy.
- Call resolution accuracy.
- File-level versus symbol-level impact comparison.
- Recommended test counts.
- Failure and unresolved reference distributions.

All benchmark results must be genuine and reproducible.

---

## 26. Technology stack

### Core engine

- Python.
- Python AST.
- NetworkX.
- pathlib.
- Dataclasses or Pydantic.
- Standard Python data structures.

### Git integration

- Git command-line tools.
- Python subprocess with safe argument handling.
- GitPython if it provides meaningful advantages.

### CLI

- Typer or argparse.
- Rich for terminal formatting.

### Storage

- JSON serialization.
- SQLite if persistent indexing is required.

### Backend

- FastAPI.
- Pydantic.
- Uvicorn.

These are optional for the initial CLI release.

### Frontend

- React.
- TypeScript.
- Next.js.
- Tailwind CSS.
- Cytoscape.js.
- Appropriate code-viewing components.

### Future AI and search

- Sentence Transformers.
- Suitable licensed code embedding models.
- BM25.
- FAISS where justified.
- InferGate integration.

### Engineering tools

- Git.
- GitHub.
- Pytest.
- Ruff.
- GitHub Actions.
- Docker where useful.
- Python packaging.

Avoid introducing unnecessary infrastructure merely for resume keywords.

---

## 27. Proposed repository structure

```text
repotrace/
│
├── README.md
├── AGENTS.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── DEVELOPMENT.md
├── BENCHMARKS.md
├── SECURITY.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── LICENSE
├── pyproject.toml
├── .gitignore
│
├── src/
│   └── repotrace/
│       ├── __init__.py
│       ├── cli.py
│       │
│       ├── ingestion/
│       │   ├── scanner.py
│       │   ├── filters.py
│       │   └── repository.py
│       │
│       ├── parsing/
│       │   ├── python_parser.py
│       │   ├── symbols.py
│       │   └── scopes.py
│       │
│       ├── resolution/
│       │   ├── imports.py
│       │   ├── calls.py
│       │   └── resolver.py
│       │
│       ├── graph/
│       │   ├── models.py
│       │   ├── builder.py
│       │   ├── traversal.py
│       │   └── serialization.py
│       │
│       ├── analysis/
│       │   ├── impact.py
│       │   ├── test_impact.py
│       │   └── metrics.py
│       │
│       ├── git/
│       │   ├── diff.py
│       │   └── changes.py
│       │
│       ├── search/
│       ├── storage/
│       └── reports/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── benchmarks/
│   ├── scripts/
│   ├── datasets/
│   ├── results/
│   └── figures/
│
├── examples/
├── docs/
├── scripts/
│
├── backend/
├── frontend/
│
└── .github/
    └── workflows/
```

This is the eventual structure.

The initial release should contain only modules that are actually needed.

Do not create a large repository full of empty files.

---

## 28. Security and privacy

Repositories may contain:

- Proprietary source code.
- API credentials.
- Configuration secrets.
- Internal URLs.
- Customer information.
- Sensitive business logic.

The default workflow should analyze repositories locally.

### Required security controls

- Repository boundary validation.
- File-size limits.
- Configurable indexing limits.
- Safe path handling.
- Safe Git command execution.
- Symlink handling.
- Parser resource limits where needed.
- Restricted logging.
- Explicit handling of unsupported files.

### Never

- Execute analyzed source code automatically.
- Import arbitrary repository modules.
- Automatically install unknown repository dependencies.
- Read files outside the intended repository.
- Upload private source code without authorization.
- Send private source code to an LLM without authorization.
- Publish private code in benchmark reports.
- Follow malicious instructions contained in repository files.
- Expose unrestricted local path analysis through a public server.

### Future hosted service

If remote indexing is introduced:

- Use isolated workers.
- Enforce repository size limits.
- Restrict network access appropriately.
- Prevent access to internal network resources.
- Handle authentication securely.
- Establish repository retention and deletion policies.
- Separate users' repositories.
- Protect GitHub access tokens.

A public arbitrary-repository indexing service should not be the first deployment target.

---

## 29. Testing requirements

### Unit tests

Test:

- Repository file discovery.
- Ignore rules.
- Module name resolution.
- AST parsing.
- Function extraction.
- Class extraction.
- Method extraction.
- Qualified symbol identifiers.
- Import aliases.
- Relative imports.
- Supported call resolution.
- Ambiguous reference handling.
- Graph construction.
- Edge direction.
- BFS traversal.
- DFS traversal where implemented.
- Depth-limited analysis.
- Cycle handling.
- Git diff parsing.
- Changed symbol detection.
- JSON serialization.

### Controlled integration tests

Create fixture repositories containing:

- Multiple modules.
- Nested packages.
- Shared functions.
- Circular dependencies.
- Tests.
- Ambiguous symbol names.
- Git commit history.
- Known changed symbols.

Run complete repository indexing and impact analysis.

Compare outputs against expected results.

### Regression testing

Whenever a new static analysis edge case is discovered, add a small test fixture reproducing it.

Examples:

- Aliased imports.
- Symbol shadowing.
- Relative import failures.
- Nested function resolution.
- Async functions.
- Deleted functions.
- Unsupported dynamic calls.

This gradually improves the reliability of the analysis engine.

### Performance testing

Measure:

- Indexing time.
- Graph construction time.
- Memory consumption.
- Impact query time.
- Performance on larger repositories.

### Continuous integration

GitHub Actions should run:

- Lint checks.
- Unit tests.
- Integration tests.
- Packaging checks.
- Supported Python-version checks.

The normal CI pipeline must not require:

- A GPU.
- Paid APIs.
- LLM credentials.
- Access to private repositories.

---

## 30. Development priorities

### P0 — Mandatory CLI MVP

- Local repository scanning.
- Python AST parsing.
- Symbol extraction.
- Stable qualified symbol identifiers.
- Common import resolution.
- Supported direct call resolution.
- Directed dependency graph construction.
- Explicit unresolved-reference handling.
- Dependency queries.
- Reverse dependency traversal.
- Basic Git diff analysis.
- Changed symbol identification for documented scenarios.
- Potential impact report.
- JSON export.
- Essential automated tests.
- Controlled benchmark fixtures.
- At least one real repository demonstration.
- Professional README and installation instructions.

### P1 — Strong additions

- Test impact recommendations.
- Additional call-resolution patterns.
- Graph visualization.
- Markdown impact reports.
- Cycle detection.
- Additional real-world benchmarks.
- Persistent index.
- Python package distribution.
- Improved CLI.
- Simple FastAPI interface.

### P2 — Developer platform

- Web dashboard.
- Interactive graph explorer.
- GitHub repository integration.
- Pull request analysis.
- Incremental indexing.
- GitHub Actions integration.
- Code search.
- Coverage-aware test recommendations.
- Repository architecture insights.
- GitHub App.

### P3 — Advanced code intelligence

- Tree-sitter support.
- Additional programming languages.
- Semantic code search.
- LLM-assisted code explanations.
- InferGate integration.
- Historical co-change analysis.
- Learned test ranking.
- Graph neural network experiments.
- Advanced architecture analysis.
- Team collaboration features.
- Self-hosted enterprise deployment.

Do not implement P2 or P3 features before the P0 analysis engine is reliable.

---

## 31. Initial two-day development roadmap

The [ten-day roadmap](ROADMAP.md) supersedes this early prototype schedule for v0.1. Days 1–3 build the parser and import graph in eight hours. Day 7 is the end-to-end impact deadline, with evaluation, packaging, and release checks on Days 8–10.

Plan approximately four hours of active development per day.

The eight-hour midpoint estimate is intentionally restricted to a small CLI-based engine.

### Day 1 — Repository parser and graph engine

Tasks:

- Finalize the supported Python syntax and resolution scope.
- Create the Python package.
- Implement repository scanning.
- Implement AST parsing.
- Extract modules, functions and classes.
- Construct qualified symbol identifiers.
- Implement common import resolution.
- Implement a small subset of direct call resolution.
- Build the directed dependency graph.
- Create controlled test fixtures.
- Implement basic graph queries.

Deliverables:

- Working repository indexer.
- Symbol table.
- Dependency graph.
- Basic dependency queries.
- Automated tests for supported patterns.
- Documented unresolved-reference behavior.

### Day 2 — Change impact analysis and release

Tasks:

- Implement Git diff parsing for supported scenarios.
- Map changed lines to symbols.
- Implement reverse dependency traversal.
- Generate explainable impact reports.
- Implement essential CLI commands.
- Add JSON export.
- Test against controlled fixtures.
- Analyze one real Python repository.
- Measure indexing and query performance.
- Complete README.
- Document limitations.
- Publish an initial release if quality permits.

Deliverables:

- RepoTrace v0.1.
- Working CLI.
- Graph export.
- Basic change impact analysis.
- Reproducible test fixtures.
- Initial performance report.
- Real repository demonstration.

### Stretch goals

Only if time remains:

- Test recommendations.
- Markdown report generation.
- Simple graph visualization.
- Additional real-world repositories.
- Package publication.

### Sprint rule

If static analysis requires more time, postpone the UI, API and AI components.

A small but correct analysis engine is preferable to an impressive-looking frontend with unreliable graph data.

---

## 32. Definition of done

RepoTrace v0.1 is complete when:

- A developer can install it using documented instructions.
- It can scan a local Python repository.
- It can parse supported Python source files.
- It extracts identifiable symbols.
- It constructs a consistent dependency graph.
- It correctly resolves its documented dependency patterns.
- It explicitly reports unresolved references.
- It supports basic dependency queries.
- It identifies changed symbols in documented Git scenarios.
- It generates a potential impact report.
- It provides evidence explaining relevant results.
- It exports machine-readable graph or impact data.
- Its important components have automated tests.
- It has been demonstrated on a real repository.
- Benchmark methodology is documented.
- Static analysis limitations are clearly explained.

The initial release does not require:

- A web dashboard.
- An LLM.
- GPU training.
- A graph database.
- Multi-language support.
- Production-scale hosted infrastructure.

Do not claim complete Python call graph resolution.

---

## 33. Open-source strategy

RepoTrace should become a professional open-source developer tool.

Include:

- Clear README.
- Installation instructions.
- Quick-start example.
- Supported syntax and dependency patterns.
- Architecture diagram.
- CLI documentation.
- Example impact report.
- Test fixtures.
- Benchmark results.
- Contribution guidelines.
- Issue templates.
- Pull request template.
- Code of conduct.
- Security policy.
- Tagged releases.
- Changelog.

Choose an appropriate license after reviewing dependency compatibility.

Possible choices include MIT or Apache 2.0.

Make it easy for contributors to:

- Add language support.
- Improve import resolution.
- Add new test fixtures.
- Improve call graph resolution.
- Implement additional graph queries.
- Fix analysis edge cases.

---

## 34. Real-world adoption strategy

RepoTrace is particularly suitable for organic developer adoption because its core functionality can be used locally without paid APIs.

Potential users:

- College developers.
- GSoC aspirants.
- Open-source contributors.
- Python developers.
- Software engineering teams.
- Hackathon participants.
- Developers maintaining large repositories.

### Initial adoption strategy

1. Use RepoTrace on my own repositories.
2. Analyze Stingray or another relevant open-source project.
3. Identify actual onboarding and navigation difficulties.
4. Record an example workflow.
5. Invite a small group of developers to try it.
6. Observe where the analysis fails.
7. Convert reported problems into test fixtures.
8. Fix issues.
9. Publish releases.
10. Encourage meaningful external contributions.

Do not promote the tool aggressively in communities without respecting their rules.

### Potential distribution channels

- GitHub.
- PyPI, once packaging and naming are verified.
- LinkedIn.
- Relevant developer Discord communities.
- Reddit communities that permit promotion.
- Hacker News Show HN.
- Open-source contributor communities.
- GSoC preparation communities.

### First 30-day targets

These are aspirational goals:

- 15 genuine external developers.
- 30 legitimately analyzed repositories.
- Five user feedback sessions.
- Initial external bug reports.
- One meaningful external contribution.
- One documented practical developer workflow.
- Repeat usage from at least some developers.

Do not count automated benchmark runs as external adoption.

---

## 35. Resume objectives

RepoTrace should demonstrate:

- Data structures and algorithms.
- Graph theory.
- Static program analysis.
- Abstract syntax trees.
- Symbol tables.
- Dependency resolution.
- Breadth-first search.
- Depth-first search.
- Software architecture.
- Git internals.
- Developer tooling.
- Python package engineering.
- Information retrieval.
- Performance benchmarking.
- Automated testing.
- Open-source development.

Proposed resume heading:

**RepoTrace — Graph-Based Code Intelligence & Change Impact Analysis Engine**

Potential technologies:

Python, AST, NetworkX, Graph Algorithms, Git, FastAPI, React.

Only include technologies actually implemented.

Potential future resume bullets:

- Engineered an AST-based static analysis engine that constructs symbol-level dependency graphs across Python repositories.
- Implemented graph traversal algorithms for explainable change impact analysis and identification of potentially affected tests.
- Indexed X repositories containing Y source files and Z lines of code with measured indexing and query performance.
- Achieved X% precision and Y% recall on a documented dependency-resolution benchmark.
- Released an open-source developer tool adopted by X external developers.

These are example bullet formats.

Do not add unverified numerical metrics.

---

## 36. Long-term product roadmap

### Version 0.1 — Static analysis CLI

- Python repository indexing.
- Symbol extraction.
- Dependency graph.
- Basic change impact analysis.
- JSON export.
- Automated tests.

### Version 0.2 — Developer experience

- Improved CLI.
- Test impact recommendations.
- Persistent repository indexes.
- Markdown reports.
- Graph visualization.
- Additional dependency-resolution support.

### Version 0.3 — Developer platform

- FastAPI backend.
- Interactive web interface.
- Code navigation.
- Search.
- Graph filtering.
- Repository architecture reports.

### Version 0.4 — GitHub integration

- Pull request analysis.
- Incremental indexing.
- GitHub Actions integration.
- Automated impact reports.
- GitHub App.

### Version 0.5 — AI-assisted intelligence

- Graph-grounded code explanations.
- Semantic code search.
- Code embeddings.
- InferGate integration.
- Repository onboarding assistant.

### Version 0.6 — Advanced analysis

- Tree-sitter integration.
- Additional programming languages.
- Improved name resolution.
- Historical co-change analysis.
- Runtime coverage integration.
- Advanced test recommendations.

### Version 1.0 — Mature developer infrastructure

- Reliable analysis across supported languages.
- Stable CLI and API.
- Professional developer interface.
- Strong benchmark suite.
- External contributors.
- Genuine adoption.
- Documented security model.
- Self-hosted and potentially commercial deployment.

---

## 37. How I want ChatGPT to assist throughout the project

Act as a combination of:

- Senior software engineer.
- Software architect.
- Static program analysis engineer.
- Compiler and language tooling engineer.
- Graph algorithms specialist.
- Developer infrastructure engineer.
- Security reviewer.
- Open-source maintainer.
- Technical mentor.

Your objective is to help me build a technically meaningful developer tool.

Do not simply generate a frontend with AI-generated code explanations.

### Before implementation

- Review the complete project context.
- Identify technical risks.
- Study relevant static analysis approaches.
- Verify current documentation.
- Finalize the supported Python syntax.
- Define the dependency-resolution scope.
- Identify unsupported dynamic behavior.
- Choose a graph schema.
- Define evaluation fixtures.
- Establish the mandatory MVP.
- Estimate the work realistically.

### During implementation

- Implement algorithms correctly.
- Use suitable data structures.
- Keep graph semantics consistent.
- Maintain clear module boundaries.
- Write tests alongside features.
- Handle ambiguous references.
- Document unsupported patterns.
- Avoid unnecessary complexity.
- Do not generate placeholder analysis results.
- Do not execute untrusted repository code.

### During algorithm development

Explain:

- Why a particular data structure is chosen.
- How AST traversal works.
- How symbols are identified.
- How scope affects name resolution.
- How dependencies are constructed.
- Why edge direction matters.
- How reverse graph traversal works.
- What BFS and DFS contribute.
- How cycles are handled.
- What the time and space complexity is.
- What limitations remain.

I want to understand the implementation well enough to explain it during technical interviews.

### During evaluation

- Use genuine test fixtures.
- Establish reliable ground truth.
- Define supported analysis patterns.
- Compare against relevant baselines.
- Measure performance.
- Report unresolved relationships.
- Do not fabricate accuracy.
- Do not confuse potential dependency impact with actual software breakage.

### During debugging

- Inspect existing implementation.
- Reproduce the issue.
- Identify the root cause.
- Create a regression test.
- Implement a robust fix.
- Verify related behavior.
- Explain the issue in simple language.
- Disclose anything that could not be tested.

### General instructions

Remember:

- Initial development time is limited.
- The project should run without a GPU.
- The core engine must not require LLMs.
- Graph accuracy is more important than visualization.
- Correctness is more important than feature count.
- I want genuine users.
- I want open-source adoption.
- I want to demonstrate fundamental computer science knowledge.

Challenge my ideas when necessary.

Do not agree with unrealistic feature requests merely because they sound impressive.

---

## 38. Persistent project documentation

Maintain:

**AGENTS.md**

Instructions for future AI coding agents.

**ARCHITECTURE.md**

Parser architecture, graph schema, relationship semantics and data flow.

**ROADMAP.md**

Completed features, active tasks and future plans.

**DEVELOPMENT.md**

Setup, installation, testing and packaging commands.

**BENCHMARKS.md**

Evaluation datasets, fixture methodology, results and hardware.

**SECURITY.md**

Repository analysis boundaries, privacy and safe execution policies.

**CHANGELOG.md**

Version history and notable improvements.

Additionally maintain a supported-patterns document covering:

- Supported Python syntax.
- Supported import forms.
- Supported call-resolution patterns.
- Unsupported dynamic behavior.
- Impact analysis limitations.
- Test recommendation limitations.

Update these documents throughout development.

The repository must remain understandable and maintainable without continued access to ChatGPT Plus.

---

## 39. Project success criteria

RepoTrace should answer four important questions.

### Does it understand code structure?

Can it reliably extract and represent supported symbols and dependencies?

### Does it provide meaningful analysis?

Can it explain potential change impact through explicit graph relationships?

### Can its results be verified?

Are dependency paths, source locations, benchmarks and limitations available?

### Do developers find it useful?

Can it improve repository exploration, code review or change analysis workflows?

Success is not measured by the number of graph nodes, technologies or AI features.

Success is measured by correctness, explainability, performance, maintainability and developer usefulness.

---

## 40. Implementation handoff

The [v0.1 technical plan and ten-day schedule](ROADMAP.md) were approved on December 19, 2026. The end-to-end impact CLI passed its acceptance checks. The [two-commit fixture design](ROADMAP.md#two-commit-fixture-design) provides the expected caller chain for impact evaluation.

The local workspace compares base and head revisions and shows changed symbols, direct and indirect dependents, source locations, and diagnostics. Users can inspect the selected evidence path and expand its nodes to see incoming and outgoing one-hop edges from the comparison's head commit. The workspace and expansion passed verification against the CLI quickstart. [Workspace quickstart](README.md#local-impact-workspace)

### Initial planning requirements

The initial technical plan addressed the following requirements.

1. Review the complete project context.
2. Identify flaws and unrealistic assumptions.
3. Evaluate Python AST as the initial parsing technology.
4. Define the exact supported syntax and call-resolution patterns.
5. Finalize the symbol identification scheme.
6. Finalize the node and edge schemas.
7. Establish consistent dependency direction.
8. Design import and call resolution.
9. Establish unresolved-reference handling.
10. Design the Git diff and changed-symbol pipeline.
11. Finalize reverse dependency traversal.
12. Determine the achievable test impact functionality.
13. Create a reliable fixture-based evaluation methodology.
14. Select suitable real-world repositories.
15. Define the CLI commands.
16. Finalize security and privacy boundaries.
17. Identify the smallest useful MVP.
18. Create a realistic implementation sequence for six to ten hours of initial development.
19. Clearly distinguish mandatory features from stretch goals.

Present any new large-scale implementation plan for approval before beginning that work. The current v0.1 implementation follows the approved roadmap.

The ultimate goal is to make RepoTrace a serious open-source code intelligence engine that demonstrates my ability to build software using fundamental computer science concepts.

Do not optimize for superficial resume impressiveness.

Build something that developers would genuinely find useful.
