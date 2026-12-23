# blood-html

HTML for [Blood](https://github.com/anomalyco/blood), read and written. Reading: the text of a
document or fragment, character references decoded as HTML defines them, and start tags with
their attributes. Writing: typed builders and templates checked when the program is compiled,
with every value escaped. Package and namespace `html`. Pure Blood, no I/O.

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

## Writing HTML

Two ways, which mix: builders, where each element is a method of the content it may stand in,
and templates, HTML that the compiler checks against a struct's fields. Either way a value is
escaped for where it stands, and only an `html.SafeHtml` reaches the page as markup.

### Builders

```blood
let page = html.document(lang: "en") { d =>
    d.head { h =>
        h.charset_utf8()
        h.title("Hello")
    }
    d.body { b =>
        b.h1 { p => p.text("Hello") }
        b.p(class: "lede") { p =>
            p.text("Read the ")
            p.a(docs) { a => a.text("docs") }
            p.text(", ${name}.")
        }
        b.ul { l =>
            for step in steps { l.li { i => i.text(step) } }
        }
    }
}
```

- **Content is a type.** `html.Flow` (what `body`, `div` and `li` hold), `html.Phrasing` (what
  `p`, `h1`, `a` and `em` hold), `html.List` (what `ul` and `ol` hold: only `li`), `html.Head`
  and `html.Page`. An element is a method only of the content it may stand in, and its closure
  gets the content it holds, so `p.div`, `l.p` or `h.p` doesn't compile. `a` holds what its
  parent does.
- **Attributes are typed.** Global ones (`id`, `class`, `title`, `lang`, `hidden`) are labeled
  arguments on every element: `b.p(class: "lede") { ... }`. Required ones come first: `a` takes
  its `href` and `img` its `src` (each an `html.Url`) and `alt`: `p.a(docs, target: .Some(.Blank))`,
  `p.img(logo, "Logo")`. `target` is an `html.Target` and `rel` a list of `html.Rel`.
- **`html.Url`** is a URL an attribute may hold: `html.Url.parse(s)` answers `None` unless it's
  relative or `http`, `https` or `mailto`, so a `javascript:` URL can't be made. `u.join("health")`
  appends relative text.
- **Text is escaped**: `text(s)` writes `& < > " '` as references. `safe(v)` writes an
  `html.SafeHtml`, which only a builder, a template, or `html.SafeHtml.trusted(s)` (markup the
  program wrote itself, such as a stylesheet) makes. `h.style(...)` takes one.
- `html.document(...)` answers the page as an `html.SafeHtml`, `<!doctype html>` first;
  `html.fragment { f => ... }` answers flow content on its own. `v.as_str()` or `v.into_str()`
  gives the text.

### Templates

```blood
@derive(html.Item)
@html.Item(src: """
    <li><a href="{{url}}">{{name}}</a>{{#if beta}} <span class="beta">beta</span>{{/if}}
    <ol>{{#each steps as s}}<li>{{s}}</li>{{/each}}</ol></li>
    """)
pub struct readme.Client {
    name: str
    url: html.Url
    beta: bool
    steps: Vec<str>
}

let items = html.render_items(readme.Client { name: "opencode", url: home, beta: true, steps: ["Add the server", "Ask for a watch"] })
```

The deriver reads the template when the program is compiled and checks it against the elements
this package knows (`spec.blood`) and the struct's fields. A template that doesn't check is a
compile error naming its line:

```text
[expand] rejected derive_attr: template line 32: <div> can't stand here: this holds phrasing content
[expand] rejected derive_attr: template line 79: <a href="{{prompt}}">: `prompt` is str; a URL attribute takes an html.Url
[expand] rejected derive_attr: template line 59: `{{promt}}`: the struct has no field `promt`
```

- **What a template is:** `html.Template` is flow content (what a `div` holds), rendered with
  `html.render(v)`. `html.Inline` is phrasing content, and is a `Template` too. `html.Item` is
  list items, rendered with `html.render_items(v)`. `html.Document` is a whole page,
  `<!doctype html>` first, rendered with `html.render_page(v)`. Builders take templates too:
  `f.render(v)`, `p.render(v)` for an `Inline`, `l.render(v)` for an `Item`.
- **Holes:** `{{name}}` is a field, a `{{#each}}` item, or a field of one (`{{item.title}}`). As
  content, a `str`, an `html.Url` or an integer is escaped text, an `html.SafeHtml` is markup, and
  a struct is another template: an `Inline` inside phrasing content, an `Item` inside a list, a
  `Template` elsewhere. In an attribute, a hole is text or a number. A URL attribute (`href`,
  `src`, `cite`) takes an `html.Url`, which relative text may follow (`{{base}}health`). A
  boolean attribute (`hidden`, `reversed`) takes a `bool` and is written bare when it holds.
- **Blocks:** `{{#each list as name}}...{{/each}}` over a `Vec`, and
  `{{#if flag}}...{{else}}...{{/if}}` on a `bool`. A block stands between elements and closes
  inside the element it opened in.
- **Markup:** elements close in order (`</b></p>`, never `</p></b>`), each stands where its
  content model allows (`<li>` only in a list, no `<div>` in a `<p>`), void elements (`br`,
  `img`, `meta`) have no end tag, attributes are quoted and are the element's own or global ones,
  required ones are there (`<a href>`, `<img src alt>`), and there's never an `on*` handler or a
  `style` attribute. A URL written as text must be relative, `http`, `https` or `mailto`, after
  its references are decoded. A `<` in text is written `&lt;`.
- `<style>` holds its text as it stands, with no holes. Comments are left out. Everything else
  is written as the template has it, whitespace included.

The builders and templates know about 60 elements: the document, head (`title`, `meta`, `link`,
`style`), sections, headings, paragraphs, lists, `pre`, `blockquote`, `hr`, `a`, `img`, `br`,
and the inline ones (`em`, `strong`, `code`, `span`, `small`, `time`, ...). Forms, tables,
`script`, media and embedded content aren't written yet.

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
| `build_tests.blood` | Builders: documents, lists, links, images, URLs, escaping |
| `template_tests.blood` | Templates: holes, blocks, nesting, escaping, documents, templates in builders |
| `template_refusal_tests.blood` | What templates refuse, with the deriver run on a schema built in the test |
| `readme_tests.blood` | This README's examples |

The committed corpus holds items from the Rust and Go blogs (licensed for redistribution), three
web pages and eight files of edge cases. A wider one, 89 documents from 15 other news and blog feeds and sites,
was checked too, but isn't redistributed: put such files in the gitignored `fixtures/local/corpus`
and the tests check them as well. `tools/jsoup-expected.sh` rewrites the expected text with
Docker. One difference from
jsoup is deliberate: `&#xD800;` (a surrogate) is U+FFFD, as the HTML standard says, where
jsoup writes `?`.
