# Repository settings

These are the current repository settings. To change them, open the "About"
section (gear icon) on the repository page and edit the description, website
and topics. Update this file at the same time so it stays in sync.

## Description (About)

```text
A small programming language written from scratch in Python: lexer, parser, bytecode compiler, reference VM, fast backend, maps, modules, a Bibo stdlib with a web toolkit and SQLite, REPL and tests. No dependencies. v0.11.0 adds sets, bitwise operators, slice steps, finally, json and time. Site: https://axdeshwid.github.io/bibo/ (built by Bibo itself)
```

## Website

```text
https://axdeshwid.github.io/bibo/
```

Set as the "Website" field on the GitHub About panel. The site is built by
Bibo itself: `website/site.bibo` reads the repository and fills the templates
in `website/templates/`; `.github/workflows/pages.yml` runs it and deploys
`_site` (GitHub Pages source: GitHub Actions).

## Topics

```text
programming-language
bytecode
virtual-machine
compiler
python
learning
education
from-scratch
lexer
parser
repl
modules
standard-library
windows-installer
packaging
vscode-extension
performance
code-generation
web-framework
web-development
```

GitHub allows up to 20 topics and recommends lowercase names with hyphens.

## Social preview

Optional: upload a screenshot of the REPL, of `examples/recursion.bibo`
output, of a `.bibo` file open in VS Code with highlighting, or of the notes
example running in a browser (Settings -> General -> Social preview). Real
screenshots of the website pages are also good candidates.
