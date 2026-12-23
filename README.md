# blood-html

HTML as text for [Blood](https://github.com/anomalyco/blood): the text of a document or
fragment, character references decoded as HTML defines them, and start tags with their
attributes. Package and namespace `html`. Pure Blood, no I/O.

> Blood is pre-alpha, and so is this library.

```blood
let text = html.text("<p>Hello <b>world</b> &amp; friends</p><p>again</p>")
// "Hello world & friends again"
let links = html.tags(page, "link")
let feeds = links.filter { l => l.attr("rel") == .Some("alternate") }
```

## `html.text(doc)`

The text a reader sees, the way jsoup's `Document.text()` gives it:

- Tags and comments are dropped. `<script>`, `<style>`, `<noframes>`, `<iframe>`,
  `<noembed>` and `<xmp>` are dropped with their contents.
- Character references are decoded (below).
- Block elements and `<br>` separate the words around them; inline elements don't
  (`<span>in</span><span>line</span>` is `inline`).
- Runs of whitespace, no-break spaces included, become one space, and the result is trimmed.
  Inside `<pre>`, `<listing>` and `<textarea>`, text is kept as written. A newline right after
  `<pre>` or `<textarea>` isn't part of its text.
- `<textarea>` and `<title>` hold text only: a tag inside them is text.
- A `<` that starts no tag (`5 < 6`, `I <3 it`) is text.

It reads the markup in one pass and builds no tree, so markup that relies on the HTML
parser's error recovery is read leniently rather than exactly. It's checked against jsoup on a
corpus of real feed content and pages, plus edge cases (see Testing).

## References

`html.decode(text)` decodes character references as in a document's text, and
`html.decode_attr(value)` as in an attribute value:

- All 2,125 named references in the WHATWG list (`&amp;`, `&mdash;`, `&NotEqualTilde;`), from
  `entities.blood`, which `tools/entities.py` generates from the list.
- The 106 legacy names a document may write without their `;` (`&copy 2026`, `&ampx`). In an
  attribute, such a name followed by a letter, a digit or `=` stays as it is, so
  `?a=1&copy=2` keeps its query.
- Numeric references, decimal and hex, with or without `;`. Zero, a surrogate and anything
  past U+10FFFF become U+FFFD; 0x80 to 0x9F are read as Windows-1252 (`&#128;` is `€`).

Anything else that starts with `&` stays as it is (`AT&T`, `&NotAnEntity;`).

`html.entity(name)` looks up one name (without `&` and `;`), and `html.code_point(n)` gives
the text of a numeric reference.

## Tags

`html.tags(doc, name)` answers every start tag named `name` (any case) outside comments and
raw-text elements, as an `html.Tag`: its name and its attributes in order, names in lower case
and values decoded. A repeated attribute keeps its first value. `tag.attr(name)` reads one, and
an attribute without a value reads as `""`.

## Testing

```sh
blood test     # unit tests, the corpus, and jsoup in Docker when a daemon answers
blood check && blood lint
```

| File | Covers |
|---|---|
| `html_tests.blood` | Text, whitespace, raw text, truncated markup, references, tags |
| `corpus_tests.blood` | `html.text` of each file in `fixtures/corpus` against `fixtures/expected`: jsoup 1.24.1's `Document.text()` of it |
| `jsoup_tests.blood` | Runs jsoup in Docker on the corpus, so `fixtures/expected` can't go stale |
| `readme_tests.blood` | This README's examples |

The committed corpus holds items from the Rust and Go blogs (licensed for redistribution), three
web pages and eight files of edge cases. A wider one, 89 documents from 15 other news and blog feeds and sites,
was checked too, but isn't redistributed: put such files in the gitignored `fixtures/local/corpus`
and the tests check them as well. `tools/jsoup-expected.sh` rewrites the expected text with
Docker. One difference from
jsoup is deliberate: `&#xD800;` (a surrogate) is U+FFFD, as the HTML standard says, where
jsoup writes `?`.
