## Description

Add support for the **Bibo** programming language (`.bibo`).

Bibo is a small, beginner-friendly programming language written from scratch in
Python. It has its own lexer, parser, bytecode compiler, stack VM, fast Python
backend, standard library with a web toolkit and SQLite, REPL, formatter,
language server and VS Code extension. `.bibo` is used for the standard
library, examples, tools and the project website itself.

- Language: Bibo
- Extension: `.bibo`
- Scope: `source.bibo`
- Grammar repository: https://github.com/axdeshwid/bibo-grammar (MIT)
- Official repository: https://github.com/axdeshwid/bibo

## Checklist

- [ ] **I am adding a new extension to a language.**
  - [ ] The new extension is used in hundreds of repositories on GitHub.com
    - Search results for each extension:
      - <SEARCH_URL>
        (`extension:bibo NOT is:fork`, currently <COUNT> indexed files; update
        when the 2,000-file threshold is met)
  - [ ] I have included a real-world usage sample for all extensions added in this PR:
    - Sample source(s):
      - https://github.com/axdeshwid/bibo/blob/main/linguist/samples/todo_list.bibo
      - https://github.com/axdeshwid/bibo/blob/main/linguist/samples/guestbook.bibo
    - Sample license(s): MIT, Copyright (c) 2026 Axdesh
  - [ ] I have included a change to the heuristics to distinguish my language from others using the same extension.

- [ ] **I am adding a new language.**
  - [ ] The extension of the new language is used in hundreds of repositories on GitHub.com.
    - Search results for each extension:
      - <SEARCH_URL>
        (`extension:bibo NOT is:fork`, currently <COUNT> indexed files; include
        the total and a few independent owners when opening the PR)
  - [ ] I have included a real-world usage sample for all extensions added in this PR:
    - Sample source(s):
      - https://github.com/axdeshwid/bibo/blob/main/linguist/samples/todo_list.bibo
      - https://github.com/axdeshwid/bibo/blob/main/linguist/samples/guestbook.bibo
    - Sample license(s): MIT, Copyright (c) 2026 Axdesh
  - [ ] I have included a syntax highlighting grammar: https://github.com/axdeshwid/bibo-grammar
  - [ ] I have added a color
    - Hex value: `#0f766e`
    - Rationale: Bibo's brand and website accent color is teal `#0f766e`
      (the same color is used by the Bibo logo, website and VS Code icon).
  - [ ] I have updated the heuristics to distinguish my language from others using the same extension.

## Additional notes

- `.bibo` does not conflict with any extension currently in `languages.yml`.
- The samples use real language features: functions, loops, maps, lists, string
  building, `web` routes and templates (`guestbook.bibo`) and a complete small
  console program (`todo_list.bibo`). Both are copied unchanged from
  `examples/` in the Bibo repository under the MIT license.
- The grammar repository is MIT licensed and has a single `.tmLanguage.json`
  file with `scopeName: "source.bibo"`.
- The language is already used in the wild; the search query
  `extension:bibo NOT is:fork` lists the public `.bibo` files. The count and
  owner distribution will be updated here when the Linguist usage threshold is
  reached.
