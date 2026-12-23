# blood-html

HTML for [Blood](https://github.com/anomalyco/blood), read and written. Reading: the text of a
document or fragment, character references decoded as HTML defines them, and start tags with
their attributes. Writing: templates checked when the program is compiled, with every value
escaped. Package and namespace `html`. Pure Blood, no I/O.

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
an attribute without a value reads as `""`. `html.start_tags(doc)` answers every start tag.

## Writing HTML

HTML is written with templates: HTML on a struct, which the compiler checks against the
elements this package knows and the struct's fields. Every value is escaped for where it
stands, and only an `html.SafeHtml` reaches the page as markup.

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
  `<!doctype html>` first, rendered with `html.render_page(v)`. Each answers an `html.SafeHtml`:
  `v.as_str()` or `v.into_str()` gives the text.
- **Holes:** `{{name}}` is a field, a `{{#each}}` item, or a field of one (`{{item.title}}`). As
  content, a `str`, an `html.Url` or an integer is escaped text, an `html.SafeHtml` is markup, and
  a struct is another template: an `Inline` inside phrasing content, an `Item` inside a list, a
  `Template` elsewhere. In an attribute, a hole is text or a number. A URL attribute (`href`,
  `src`, `cite`) takes an `html.Url`, which relative text may follow (`{{base}}health`). A
  boolean attribute (`hidden`, `reversed`) takes a `bool` and is written bare when it holds.
- **Blocks** stand between elements, and close inside the element (or case) they opened in:
  - `{{#each list as name}}...{{/each}}` over a `Vec`.
  - `{{#if flag}}...{{else}}...{{/if}}` on a `bool`, or on an `Option`, for whether it holds a
    value. `{{#if found as v}}` names the value `v` until `{{else}}` or `{{/if}}`; an `Option` is
    never written as it stands.
  - `{{#match stage}}{{#case Beta}}...{{#case Stable}}...{{/match}}` on an enum without payloads:
    a `{{#case}}` for each variant, or an `{{else}}` for the rest. Only whitespace comes before
    the first case.
- **Markup:** elements close in order (`</b></p>`, never `</p></b>`), each stands where its
  content model allows (`<li>` only in a list, no `<div>` in a `<p>`), void elements (`br`,
  `img`, `meta`) have no end tag, attributes are quoted and are the element's own or global ones,
  required ones are there (`<a href>`, `<img src alt>`), and there's never an `on*` handler or a
  `style` attribute. A URL written as text must be relative, `http`, `https` or `mailto`, after
  its references are decoded. A `<` in text is written `&lt;`.
- `<style>` holds its text as it stands, with no holes. Comments are left out. Everything else
  is written as the template has it, whitespace included.
- **Values:** `html.Url.parse(s)` answers `None` unless `s` is relative or `http`, `https` or
  `mailto`, so a `javascript:` URL can't be made; `u.join("health")` appends relative text.
  `html.SafeHtml.trusted(s)` is the one way to put markup the program wrote itself (a stylesheet,
  say) in a template's hole; `html.escape(s)` escapes text for HTML.

Templates know these elements, each with the attributes the HTML standard gives it:

| Kind | Elements |
|---|---|
| Document | `html`, `head`, `body`, `title`, `base`, `meta`, `link`, `style`, `script`, `noscript`, `template` |
| Sections and grouping | `section`, `article`, `nav`, `aside`, `header`, `footer`, `main`, `search`, `address`, `hgroup`, `h1`–`h6`, `p`, `pre`, `blockquote`, `div`, `figure`, `figcaption`, `hr`, `ul`, `ol`, `menu`, `li`, `dl`, `dt`, `dd`, `details`, `summary`, `dialog` |
| Text | `a`, `em`, `strong`, `small`, `s`, `cite`, `q`, `dfn`, `abbr`, `ruby`, `rt`, `rp`, `data`, `time`, `code`, `var`, `samp`, `kbd`, `sub`, `sup`, `i`, `b`, `u`, `mark`, `bdi`, `bdo`, `br`, `wbr`, `ins`, `del`, `span` |
| Embedded | `img`, `picture`, `source`, `video`, `audio`, `track`, `iframe`, `canvas`, `object`, `embed`, `map`, `area`, `svg`, `math` |
| Components | `slot`, and custom elements (`my-card`): a valid custom element name, holding what its parent may, with any lower-case attribute but an `on*` handler or `style`; `href`, `src` and `action` are URLs |
| Tables | `table`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `td`, `th` |
| Forms | `form`, `fieldset`, `legend`, `label`, `input`, `button`, `select`, `datalist`, `optgroup`, `option`, `textarea`, `output`, `progress`, `meter` |

Beyond where each element stands and what it holds:

- **Nesting.** Interactive elements (`a`, `button`, `input`, `select`, `textarea`, `label`,
  `details`, `iframe`, `embed`, `video`, `audio`) are never inside an `a` or a `button`, at any
  depth. Some elements exclude others at any depth: a `form` holds no `form`, a `label` no
  `label`, a `dfn` no `dfn`, a `meter` no `meter`, a `progress` no `progress`, a `noscript` no
  `noscript`, a `caption` no `table`; `header` and `footer` hold no `header`, `footer` or `main`;
  `article`, `aside` and `nav` no `main`; `address` no heading, sectioning element, `header`,
  `footer` or `address`; `th` and `dt` no heading, sectioning element, `header` or `footer`.
- **Order.** `<html>` holds a `<head>`, then a `<body>`, and a `<head>` needs one `<title>` (and
  at most one `<base>`). `summary` comes first in `details` and `legend` first in `fieldset`,
  once each. A `table` holds `caption`, `colgroup`s, `thead`, then its rows (in `tbody`s, or
  directly, not both), then `tfoot`, with one `caption`, `thead` and `tfoot`. A `picture` holds
  `source`s, then one `img`, last. In `video` and `audio`, `source`s come before `track`s. A
  `figure` holds one `figcaption`, first or last. A `dl` starts with a `dt` and ends with a
  `dd`, or groups them all in `div`s, each of which does. An `hgroup` holds one heading, and `p`s.
  `rt` and `rp` stand in a `ruby`, and `area` inside a `map`. A page holds one `main`. Something written in a `{{#each}}` counts as repeating, so a `<caption>` there is
  refused.
- **Ids.** An `id` written out is one word, given once in a template, and never inside a
  `{{#each}}`, where it would repeat: make it a `{{...}}` there.
- **ARIA.** `role` is a WAI-ARIA 1.2 role (or a DPUB or Graphics one), and an `aria-*`
  attribute is one of ARIA 1.2's states and properties (`aria-lable` is refused), with the values
  it takes where they're fixed (`aria-live`, `aria-current`, `aria-checked`, ...). Each element
  has a role: its `role`, every one its `{{role}}` enum names, or the one HTML gives it (`a href`
  is `link`, `h2` is `heading`, `input type="checkbox"` is `checkbox`, `div` and `span` are
  `generic`, `p` is `paragraph`, ...). Then:
  - a role-specific state or property applies to the role: `aria-pressed` on a `button`,
    `aria-checked` on a `checkbox`, `radio` or `switch`, `aria-sort` on a `columnheader`,
    `aria-valuenow` on a `slider`, `meter` or `progressbar`, and so on;
  - a role that can't be named isn't: no `aria-label` or `aria-labelledby` on a `generic`
    (`div`, `span`), `paragraph`, `code`, `strong`, `emphasis`, `presentation`, ...;
  - an explicit role carries what it requires (`role="checkbox"` needs `aria-checked`,
    `slider` `aria-valuenow`, `heading` `aria-level`, `combobox` `aria-expanded`), unless the
    element has that role already;
  - elements that take no `role` (`label`, `main`, `option`, `meta`, `script`, ...) carry none,
    and an `img alt=""` (decorative) is `none` or `presentation`;
  - an explicit role stands in the context it needs (`listitem` in a `list`, `tab` in a
    `tablist`, `cell` in a `row`, `row` in a `grid`, `table` or `rowgroup`, ...), and one that
    owns others holds one (`list` a `listitem`, `tablist` a `tab`, `row` a cell, ...), looking
    through `generic`, `none` and `presentation` elements between them.
- **References** (in an `html.Document`, whose ids are all written out). Each id an attribute
  names exists: `label for` (on a labelable element: `button`, `input`, `meter`, `output`,
  `progress`, `select` or `textarea`), `list` (a `datalist`), `headers` (`th`s), `form` (a
  `form`), `aria-labelledby`, `aria-describedby`, `aria-controls` and the other ARIA references,
  `popovertarget`, `commandfor`, and an `a` or `area`'s `#fragment` link (`#` and `#top` aside).
  A template of part of a page may name ids elsewhere in it, so its references aren't checked.
- **Attributes.** HTML attribute names are lower case. An attribute with a fixed set of values
  (`input type`, `form method`, `button type`, `th scope`, `track kind`, `loading`, `preload`,
  `crossorigin`, `referrerpolicy`, `dir`, `role`, `aria-live`, ...) is written with one of them,
  or is one `{{...}}` of an enum whose variants each name one: a variant's name in kebab case
  (`DatetimeLocal` is `datetime-local`) or in lower case (`AlertDialog` is `alertdialog`). An
  attribute whose values include `true` and `false` (`aria-hidden`, `draggable`) also takes a
  `bool`. `html.InputType`, `html.FormMethod`, `html.ButtonType`, `html.Dir` and `html.Loading`
  are ready-made. An `input` whose `type` is such a `{{...}}` has attributes that suit every type
  the enum names. A boolean attribute (`required`, `disabled`, `checked`,
  `controls`, `defer`, ...) is written bare, or as `name="{{flag}}"`. `<li value>` is for an
  `ol`'s items.
- **Values.** A value written out has the syntax its attribute takes: integers (`width`,
  `tabindex`, `colspan`, `maxlength`, `aria-level`, ...), numbers (`meter`'s `value`, `min`,
  `max`; `step`, which may also be `any`), dates and times (`datetime`: `2026-12-23`, `14:30`,
  `2026-12-23T14:30Z`, `2026-W52`, `PT2H`, `4h 18m`), language tags (`lang`, `hreflang`,
  `srclang`), MIME types (`type` on `source`, `link`, `object`, `embed`, `a`; `script`'s also
  `module` and the like), `integrity` digests, `accept` lists, `autocomplete` tokens (`email`,
  `shipping postal-code`, `section-a work tel webauthn`), `link sizes`, `img` and `source`
  `sizes` (`(max-width: 600px) 480px, 50vw`), `media` (`print`, `screen and (min-width: 600px)`,
  `(width >= 40em)`, with known media features), `pattern` (balanced, well-formed), `accesskey`
  characters, `coords` (by `shape`), and browsing context names (`target`: a name, or `_blank`,
  `_self`, `_parent`, `_top`). An `input`'s `value`, `min` and `max` are values of its type (a
  date for `date`, a `#rrggbb` color for `color`, ...). A `{{...}}` in a number attribute is an
  integer, unsigned where the number can't be negative. `<meta>` has one of `name`,
  `http-equiv`, `charset`, `itemprop` or `property`, with `content` unless it's `charset`, which
  is `utf-8`.
- **URLs.** `srcset` and `imagesrcset` are written out, with no `{{...}}`, and each candidate's
  URL must be relative, `http` or `https`, with a density (`2x`) or width (`480w`, which needs
  `sizes`) descriptor. `iframe sandbox` takes only sandbox flags, and not both `allow-scripts`
  and `allow-same-origin`, which together undo the sandbox. `iframe` needs `src` and `title`, and has no
  `srcdoc`; `object` needs `data` and `embed` `src`, all URLs.
- **Tags.** Only a void element (`br`, `img`, `input`, ...) may be written self-closed in HTML:
  `<div/>` would leave the `div` open. `script` holds its text as it stands, like `style`, and
  its `src` is a URL. `title`, `option`, `rp` and `textarea` hold only text.
- **Forms.** An `input`'s attributes suit its `type` (`text` when it has none): `checked` only
  for `checkbox` and `radio`, `min`, `max` and `step` for dates, times, numbers and ranges,
  `minlength`, `maxlength`, `pattern` and `size` for text-like types, `multiple` for `email` and
  `file`, `accept` for `file`, `src` and `alt` for `image`, and so on. A `select` without
  `multiple` has at most one `selected` option written out.
- **SVG and MathML** are foreign content: element names keep their case (`linearGradient`),
  elements may be self-closed (`<path d="..."/>`), and attributes are any but an `on*` handler or
  `style`. In SVG, `href` and `xlink:href` are URLs, checked like an `a`'s. MathML takes no
  `href`. Only known elements are allowed: SVG's shapes, text, gradients, filters, `use`,
  `image` and `a`, and MathML's presentation elements. SVG's `script`, `style`,
  `foreignObject` and animation elements (which can set any attribute, `href` included) aren't.
  A hole in foreign content is text, never markup.

Not checked when compiled: that an `id` written as a `{{...}}` is unique, or that the ids such
holes name exist; `html.id_problems(page)` checks a rendered page for both, for a test. Nor the
full syntax of `pattern` (it's read for balance, not compiled) or of media feature values, `allow` (a permissions policy) and `rel` (link types are extensible), nor
what a `{{...}}` in a date, a language tag or a MIME type holds. Templates don't
write `frameset` or the obsolete elements.

## Testing

```sh
blood test     # unit tests, the corpus, and jsoup in Docker when a daemon answers
blood check && blood lint
```

| File | Covers |
|---|---|
| `html_tests.blood` | Text, whitespace, raw text, truncated markup, references, tags, a rendered page's id problems |
| `corpus_tests.blood` | `html.text` of each file in `fixtures/corpus` against `fixtures/expected`: jsoup 1.24.1's `Document.text()` of it |
| `jsoup_tests.blood` | Runs jsoup in Docker on the corpus, so `fixtures/expected` can't go stale |
| `write_tests.blood` | URLs, escaping, trusted markup |
| `template_tests.blood` | Templates: holes, blocks (`each`, `if` on a `bool` or an `Option`, `match`), nesting, escaping, documents, tables, forms, media, scripts |
| `template_refusal_tests.blood` | What templates refuse, with the deriver run on a schema built in the test |
| `readme_tests.blood` | This README's examples |

The committed corpus holds items from the Rust and Go blogs (licensed for redistribution), three
web pages and eight files of edge cases. A wider one, 89 documents from 15 other news and blog feeds and sites,
was checked too, but isn't redistributed: put such files in the gitignored `fixtures/local/corpus`
and the tests check them as well. `tools/jsoup-expected.sh` rewrites the expected text with
Docker. One difference from
jsoup is deliberate: `&#xD800;` (a surrogate) is U+FFFD, as the HTML standard says, where
jsoup writes `?`.
