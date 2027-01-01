This is a Blood package (`package.blood` + `.blood` files), package and namespace `whatwg`.
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

## Skills

Follow the `zen-of-projects` Skill (its "Blood Projects" section); this file records only project facts and exceptions. For the Blood language, follow the `blood` Skill; for design, domain modeling, effects and testing strategy, follow `zen-of-james`. They come from the `skills` and `blood-skill` MCP servers (in `.mcp.json` and `.kiro/settings/mcp.json`). Read the relevant ones before working.

## Layout

- `whatwg.blood`: reading markup: `markup_at`, `collapse`, `whatwg.tags` (references are decoded by Blood's own `pkg/html`).
- `parse.blood`: `whatwg.parse`, the tree (`whatwg.Doc`), built by HTML's tree construction rules as far as `spec.blood` goes.
- `text.blood`: `whatwg.text` and `whatwg.line`: HTML's `innerText`, blocks and inline elements from `spec.blood`.
- `write.blood`: joining URLs, and the writers templates' generated code calls, over `pkg/html`.
- `spec.blood`: the elements templates may hold, where each stands, what it holds and which attributes it takes.
- `template.blood`: `@derive(whatwg.Template)`, `whatwg.Inline`, `whatwg.Item`, `whatwg.Document`: the scanner, the checks, the code written, and each template's lens (`impl whatwg.Lens`, `impl whatwg.Extract`).
- `lens.blood`: reading a page back through a template: the pattern, the matcher, the captures and the helpers the generated code calls.
- `select.blood`: CSS selectors on a parsed document.
- `extract.blood`: `@derive(whatwg.Extract)`: selectors and field types checked against `spec.blood`.
- `clean.blood`: `@derive(whatwg.Policy)` and `whatwg.clean`.
- `stylesheet.blood`: `@derive(whatwg.Stylesheet)` and `whatwg.read_sheet`: CSS read and checked against `spec.blood` (elements, their attributes and values, global attributes, `whatwg.is_media`) and CSS's own lists (properties, pseudo-classes, pseudo-elements, at-rules), which are this file's.
- `check.blood`: `whatwg.check`: any markup held to the template rules, by running the template deriver on it.
- `fixtures/corpus`, `fixtures/expected`: documents, and `whatwg.text` of each, reviewed. `HTML_WRITE_EXPECTED=1 blood test corpus_tests.blood` writes them afresh: read the diff before committing it.
- `*_tests.blood`: unit tests.

## Rules

- `whatwg.text` follows HTML's `innerText`. A change that makes a corpus file's text differ is reviewed: the new text must be what the standard gives.
- Add a corpus file for each bug found in real content, and regenerate `fixtures/expected`.
- Pure Blood: no I/O, no capabilities outside the tests.
- Every README code example has a matching test in `readme_tests.blood`.
- HTML is written with templates only; `spec.blood` is the one list of elements, and what reads HTML (the parser's void elements, `whatwg.text`'s blocks, selector checks, `whatwg.clean`) takes what it knows of elements from it.
- A rule is written once: `whatwg.check` reuses the template checks, and `whatwg.clean`'s output must pass `whatwg.check`.
- A template must read back what it renders: a new template feature comes with its lens and a round trip in `lens_tests.blood`.
- A template rule is tested in `template_refusal_tests.blood` with the message it gives; a stylesheet rule in `stylesheet_tests.blood`.
- Keep `blood lint` free of findings in this package.

## Exceptions

What stays ours where Blood's `std` or `pkg/html` comes close (compared with Blood 0.0.30's `std.sig` and `pkg.sig`):

- `whatwg.collapse` and the `space_at`/`trim_spaces` helpers: `std.text.trim` and `std.text.is_ascii_space` don't count U+00A0, which `whatwg.text` folds as a space.
- `whatwg.join_url`: appends relative text to a base (`/app/` and `health`); `std.url.resolve` resolves it, replacing the base's last segment and query.
- `whatwg.is_relative_url`: neither has a "no scheme" test; `html.is_safe_url` also passes allowlisted schemes.
- The template's name rule (`is_name` in `template.blood`): stricter than `html.is_valid_attr_name` on purpose (a letter first, then letters, digits, `-`, and `:`/`_` in attributes).
- Writers the generated code calls that are a composition, not one call in `std` or `pkg/html`: `put_safe`, `put_url`, `safe_text`, `vec_with` (`std.Vec.push` returns nothing), `unwrap_some` (`std.Option.get` fails), `url_or_empty`, `u64_or_zero`, `i64_or_zero`, `first_str`. The ones that are one call (`push_str`, `escape_text_into`, `Vec.len`, `Option.is_some`, `Vec.new`, `Vec.get_cloned`) are named in the derivers' `uses` directly: a package that depends only on `whatwg` runs that code.
- `whatwg.is_float` and `whatwg.is_number`: HTML's number syntax; `std.num.parse_f64` also takes `+1`, `1.`, `inf` and `nan`.
- `whatwg.is_datetime` and the date, time and zone checks in `spec.blood`: HTML's date and time strings (`2025-01-01T10:00`, a space for `T`, no seconds), which `std.time.parse_rfc3339` refuses; `time.is_valid_zone_name` is for IANA names, not HTML's `Z`/`+05:00`.
- The parser, selectors, `whatwg.text`, `whatwg.clean`, `whatwg.check` and the lens: `pkg/xml` is XML, and `html.parse` (and its `html.Tree`) is a tolerant parser, not HTML's tree construction: it makes no `html`, `head` or `body`, leaves misplaced table content in the table, lower-cases SVG names (`lineargradient`), drops comments, keeps `title` and `script` text on the element, and fails past depth 128 where `whatwg.parse` stops nesting at 512 as browsers do.

## Maintenance routine

`.factory/MAINTENANCE.md`, run by a scheduled routine.

## Hostile input

Documents are untrusted. The parser caps open elements at 512 (as browsers do), so `whatwg.text`, `outer_html` and the other walks over the tree can recurse without overflowing the stack: keep any new recursive walk within that bound. Tested in `parse_tests.blood`.

Work over a document stays linear in its size: the template scanner counts lines as it goes and matches `</script>`/`</style>` without lowering the whole source, and `whatwg.text` finds each table's last row once (`check_tests.blood`, `whatwg_tests.blood`).

`whatwg.check` runs the template deriver's body (`derive_plan`) without the deriver's `@budget`, so its time is linear in the document's size rather than capped: a caller bounds what it accepts, as for `whatwg.parse`. Templates and checked documents nest at most 512 elements deep (`max_depth`, shared with the parser), which bounds the per-element checks over ancestors; order checks, the roles children carry and ids (a `std.BTreeMap`, not a hashed map, since ids come from the document) don't grow with a long run of children (`check_tests.blood`).

Selectors are trusted (written in code), documents aren't. A `whatwg.Doc` carries a sibling index (`indexed` in `parse.blood`), so pseudo-classes and `+`/`~` read a node's place in constant time, and a selector run memoizes each (node, compound) answer, including "an ancestor matches" and "a previous sibling matches", so descendant and `~` chains take linear time (`select_tests.blood`).

The lens matcher (`lens.blood`) compiles a template to one program per element and searches with its alternatives in a list, not on the call stack. Whether the rest of a program matches depends only on the instruction, the cursor and, for each open `{{#each}}`, whether its iteration has moved: each such state is tried once, so matching takes time linear in the page for a given template. Keep that true of any new instruction: what it does may depend on captures and scope only through the names it gives (`lens_tests.blood`).
