# Repository settings

These are the current repository settings. To change them, open the "About"
section (gear icon) on the repository page and edit the description, website
and topics. Update this file at the same time so it stays in sync.

## Description (About)

```text
Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. Build web apps, desktop tools and games with the Bibo IDE, REPL and debugger. v2.12.2 · Site built by Bibo itself · https://axdeshwid.github.io/bibo/ · Grammar https://github.com/axdeshwid/bibo-grammar
```

## Website

```text
https://axdeshwid.github.io/bibo/
```

Set as the "Website" field on the GitHub About panel. The site is built by
Bibo itself: `docs/website/site.bibo` reads the repository and fills the templates
in `docs/website/templates/`; `.github/workflows/pages.yml` runs it and deploys
`_site` (GitHub Pages source: GitHub Actions).

## Topics

```text
bibo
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
web-framework
web-development
```

GitHub allows up to 20 topics and recommends lowercase names with hyphens.
`bibo` is the primary identity topic; `code-generation` was dropped to stay
within the 20-topic limit.

## Social preview

Optional: upload a screenshot of the REPL, of `examples/recursion.bibo`
output, of a `.bibo` file open in VS Code with highlighting, or of the notes
example running in a browser (Settings -> General -> Social preview). Real
screenshots of the website pages are also good candidates.
