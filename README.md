# blood-html

HTML for [Blood](https://github.com/anomalyco/blood), read and written, with one description of
HTML behind both: `spec.blood`, which says for each element where it may stand, what it may
hold and which attributes it may carry, with what values. Package and namespace `whatwg`. Pure
Blood, no I/O.

- **Reading:** `whatwg.parse` builds a tree by HTML's rules; `whatwg.text` gives the text a browser
  shows; selectors find elements; `@derive(whatwg.Extract)` reads a typed struct from a page, its
  selectors checked when compiled; `whatwg.clean` makes markup safe to show by a policy that's an
  enum.
- **Writing:** templates on structs, checked when compiled against the spec and the struct's
  fields, every value escaped; `whatwg.check` holds any markup to the same rules.
- **Both:** every template is a lens: it reads back the page it renders.
- **Styling:** stylesheets on structs, checked when compiled against the same spec: their
  selectors, properties, custom properties and animations.

> Blood is pre-alpha, and so is this library.

## Reading HTML

### `whatwg.parse(src)`

A document as a tree (`whatwg.Doc`), built the way HTML's tree construction builds one, as far as
the elements in `spec.blood` go: void elements; the end tags a start tag implies (a block closes
an open `p`, an `li` the open `li`, a `dd` or `dt` the open one, a heading an open heading, an
`option` the open option); the `tbody` and `tr` that rows and cells are put in, and content
misplaced in a table moved before it; `head` and `body` made when they're missing; raw text in
`script` and `style`; `textarea` and `title` holding text only; SVG and MathML, with their names'
case. CR LF reads as LF.

```blood
let d = whatwg.parse("<ul id=\"menu\"><li>Home<li><a href=\"/about\">About</a></ul>")
let menu = d.first("ul") ?? return
let items = d.children(menu)        // the two li elements
let link = d.select_first("li > a[href]") ?? return
let href = d.attr(link, "href")     // .Some("/about")
let markup = d.outer_html(menu)     // "<ul id=\"menu\"><li>Home</li><li><a href=\"/about\">About</a></li></ul>"
```

Node `0` is the root. `d.node(id)` is an `whatwg.Node` (its `kind`, `name`, `attrs`, `text`,
`parent`, `children`); `d.name`, `d.attr`, `d.children`, `d.parent`, `d.descendants`,
`d.elements`, `d.first(name)`, `d.body()`, `d.inner_html` and `d.outer_html` read it.

### `whatwg.text(src)`

The text a browser shows: HTML's `innerText`, with what's a block taken from the content models:

- Elements that stand in flow content but not phrasing content (`p`, `div`, `li`, `h2`,
  `blockquote`, `table`, ...) are on lines of their own, and a `p` has a blank line before and
  after it. `br` is a newline. A table's cells are separated by tabs and its rows by newlines.
- Runs of whitespace are one space, and spaces at a line's start and end go, except in `pre`,
  `textarea` and `listing`, whose text is kept as written.
- What isn't rendered is left out: `head`, `script`, `style`, `template`, `noscript`,
  `datalist`, images and other embedded content, SVG, elements with `hidden`, and a closed
  `details` but its `summary`. Of an element that isn't rendered itself (a `title`),
  `d.text(id)` gives its text content.

```blood
let text = whatwg.text("<p>Hello <b>world</b> &amp; friends</p><p>again</p>")
// "Hello world & friends\n\nagain"
let line = whatwg.line("<p>Hello <b>world</b></p><p>again</p>")
// "Hello world again"
```

`whatwg.line` is the same text on one line. `d.text(id)` is one node's.

### Selectors

`d.select(sel)` answers the elements CSS selector `sel` matches, in document order;
`d.select_in(id, sel)` those under `id`, and `d.select_first(sel)` the first. Supported: type
(`p`, `*`), `#id`, `.class`, attribute tests (`[href]`, `[rel=alternate]`, `~=`, `^=`, `$=`, `*=`,
`|=`, quoted or bare values), `:first-child`, `:last-child`, `:only-child`, `:nth-child(n)`,
`:empty`, combinators (descendant, `>`, `+`, `~`), lists (`a, b`), and a leading `>` for
children of where it's run (`> li`). `whatwg.Selector.parse(s)` answers why a selector isn't one.

### `@derive(whatwg.Extract)`: typed queries

A struct whose fields say what to read from a page, each with a selector:

```blood
@derive(whatwg.Extract)
pub struct readme.Blog {
    @whatwg.Extract(select: "head > title")
    title: Option<str>
    @whatwg.Extract(select: "link[rel=alternate]", attr: "href")
    feeds: Vec<html.Url>
    @whatwg.Extract(select: "article")
    posts: Vec<readme.Post>
}

@derive(whatwg.Extract)
pub struct readme.Post {
    @whatwg.Extract(select: "h2")
    title: str
    @whatwg.Extract(select: "time", attr: "datetime")
    published: Option<str>
}

let blog = whatwg.extract<readme.Blog>(page)
```

A field's selector runs where the struct is read: the document for `whatwg.extract`, each match
for a nested struct. Its type says how many matches it takes: a `Vec` every one, an `Option` the
first if any, anything else the first, which must be there (else the struct reads as `None`).
With `attr`, a match gives that attribute: an `html.Url` for a URL attribute (only URLs it may
hold are kept), a `u64` or `i64` for a number attribute, a `bool` for a boolean one (whether the
first match has it), an enum whose variants name the values (or a `str`) for one with a fixed
set, a `str` for any other. Without, its text: a `str`, a number or an enum; a `bool` for whether
anything matches; another `whatwg.Extract` struct, read at each match.

The deriver checks each selector against the spec and each field's type against what it reads.
These don't compile:

- an element or attribute the spec doesn't know (`artcle`, `p[href]`), or a value a fixed-value
  attribute can't hold (`input[type=bogus]`);
- a selector that never matches: `ul > p`, `a a`, `img span`, `form form`, and `table > tr` (once
  parsed, a table's rows are in a `tbody`);
- an `attr` the element doesn't have, or a type that doesn't fit it: a `str` for an `href`, a
  `str` for a `width`, a `u64` for a `checked`; and `html.Html` for markup from a page, which
  isn't safe until `whatwg.clean` makes it so.

### `whatwg.clean`: a sanitizer the spec defines

```blood
@derive(Copy, whatwg.Policy)
pub enum readme.Summary { P, A, Em, Strong, Code, Pre, Ul, Ol, Li, Br, Img, Blockquote }

let safe = whatwg.clean<readme.Summary>("<p onclick=\"x()\">Hi <a href=\"javascript:y()\">there</a><script>z()</script></p>")
// "<p>Hi there</p>", an html.Html a template may hold
```

A policy is an enum of the elements to keep (`H2` is `h2`). The deriver refuses a name that isn't
an element, and the elements a cleaned fragment can't safely hold: `script`, `style`, `iframe`,
`object`, `embed`, forms and their controls, `svg`, `math`, media, and the document's own.
Cleaning parses the markup and writes the body's content again:

- An element the policy keeps, where its parent may hold it (else its content stands in its
  place), with the attributes it may carry: its own from the spec, and `title`, `lang` and
  `dir`; never an `on*` handler, `style`, `id`, `class`, `name`, `target`, `form`, ARIA or `data-*`.
  Each is kept only with a value it may hold: a URL that's relative, `http`, `https` or `mailto`,
  a number that's one, a fixed value that's among its values, a language tag, a date.
- Another element's content in its place; what's never shown (`script`, `style`, `template`,
  `iframe`, `object`, `svg`, form controls, media) dropped with its content; comments dropped.
- An `a` without a URL it keeps loses its tag, an `img` without one goes, and an `img` without
  `alt` gets `alt=""`. Text where only elements may stand goes.

What it writes passes `whatwg.check`.

## References

Character references are decoded by Blood's own `pkg/html`: `html.decode_entities(text)` as in a
document's text, and `html.decode_entities_in(value, .Attribute)` as in an attribute value. The
parser, `whatwg.tags` and `whatwg.text` read them as it does:

- All 2,125 named references in the WHATWG list (`&amp;`, `&mdash;`, `&NotEqualTilde;`).
- The 106 legacy names a document may write without their `;` (`&copy 2026`, `&ampx`). In an
  attribute, such a name followed by a letter, a digit or `=` stays as it is, so
  `?a=1&copy=2` keeps its query.
- Numeric references, decimal and hex, with or without `;`. Zero, a surrogate and anything
  past U+10FFFF become U+FFFD; 0x80 to 0x9F are read as Windows-1252 (`&#128;` is `€`).

Anything else that starts with `&` stays as it is (`AT&T`, `&NotAnEntity;`).

## Tags

`whatwg.tags(doc, name)` answers every start tag named `name` (any case) outside comments and
raw-text elements, as an `whatwg.Tag`: its name and its attributes in order, names in lower case
and values decoded. A repeated attribute keeps its first value. `tag.attr(name)` reads one, and
an attribute without a value reads as `""`. `whatwg.start_tags(doc)` answers every start tag.

## Writing HTML

HTML is written with templates: HTML on a struct, which the compiler checks against the
elements this package knows and the struct's fields. Every value is escaped for where it
stands, and only an `html.Html` reaches the page as markup.

```blood
@derive(whatwg.Item)
@whatwg.Item(src: """
    <li><a href="{{url}}">{{name}}</a>{{#if beta}} <span class="beta">beta</span>{{/if}}
    <ol>{{#each steps as s}}<li>{{s}}</li>{{/each}}</ol></li>
    """)
pub struct readme.Client {
    name: str
    url: html.Url
    beta: bool
    steps: Vec<str>
}

let items = whatwg.render_items(readme.Client { name: "opencode", url: home, beta: true, steps: ["Add the server", "Ask for a watch"] })
```

The deriver reads the template when the program is compiled and checks it against the elements
this package knows (`spec.blood`) and the struct's fields. A template that doesn't check is a
compile error naming its line:

```text
[expand] rejected derive_attr: template line 32: <div> can't stand here: this holds phrasing content
[expand] rejected derive_attr: template line 79: <a href="{{prompt}}">: `prompt` is str; a URL attribute takes an html.Url
[expand] rejected derive_attr: template line 59: `{{promt}}`: the struct has no field `promt`
```

- **What a template is:** `whatwg.Template` is flow content (what a `div` holds), rendered with
  `whatwg.render(v)`. `whatwg.Inline` is phrasing content, and is a `Template` too. `whatwg.Item` is
  list items, rendered with `whatwg.render_items(v)`. `whatwg.Document` is a whole page,
  `<!doctype html>` first, rendered with `whatwg.render_page(v)`. Each answers an `html.Html`:
  `v.as_str()` or `v.into_str()` gives the text.
- **Holes:** `{{name}}` is a field, a `{{#each}}` item, or a field of one (`{{item.title}}`). As
  content, a `str`, an `html.Url` or an integer is escaped text, an `html.Html` is markup, and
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
  `style` attribute ([but in email](#inline-styles-for-email)). A URL written as text must be relative, `http`, `https`, `mailto` or `tel`,
  after its references are decoded. A `<` in text is written `&lt;`.
- `<style>` holds its text as it stands, with no holes. Comments are left out. Everything else
  is written as the template has it, whitespace included.
- **Values:** `html.Html` and `html.Url` are Blood's own `html` package's. `html.Url.parse(s)`
  fails unless `s` is relative or `http`, `https`, `mailto` or `tel`, so a `javascript:` URL
  can't be made; `whatwg.join_url(u, "health")` appends relative text.
  `html.Html.raw_trusted(s)` is the one way to put markup the program wrote itself (a stylesheet,
  say) in a template's hole; `html.escape_text(s)` escapes text for HTML.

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
- **References** (in an `whatwg.Document`, whose ids are all written out). Each id an attribute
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
  `bool`. `whatwg.InputType`, `whatwg.FormMethod`, `whatwg.ButtonType`, `whatwg.Dir` and `whatwg.Loading`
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
holes name exist; `whatwg.id_problems(page)` checks a rendered page for both, for a test. Nor the
full syntax of `pattern` (it's read for balance, not compiled) or of media feature values, `allow` (a permissions policy) and `rel` (link types are extensible), nor
what a `{{...}}` in a date, a language tag or a MIME type holds. Templates don't
write `frameset` or the obsolete elements.

### Inline styles, for email

Mail programs drop a `<style>`, or some of it, so an HTML message is styled on its elements.
`inline_styles: true` lets a template's HTML elements carry a `style` attribute written out in the
template. A hole in one is refused, so no value reaches the CSS, and SVG, MathML and custom
elements still take none. Pages leave it off: a Content-Security-Policy without `'unsafe-inline'`
ignores inline styles.

```blood
@derive(whatwg.Document)
@whatwg.Document(inline_styles: true, src: """
    <!doctype html>
    <html lang="en">
    <head><meta charset="utf-8"><title>Your code</title></head>
    <body style="margin:0;font-family:Arial,sans-serif">
    <p style="font-size:32px;font-weight:bold">{{code}}</p>
    <p><a href="{{link}}" style="color:#b52a20">Sign in</a></p>
    </body>
    </html>
    """)
pub struct readme.CodeMail {
    code: str
    link: html.Url
}

let body = whatwg.render_page(readme.CodeMail { code: "123456", link }).into_str()
```

### `whatwg.check`: the rules, for any markup

`whatwg.check(src)` holds markup that isn't a template (a page in a file, another tool's output) to
the rules templates are held to, and answers the first problem as an `whatwg.Problem` (its `line`
and `reason`), or `None`. It's a whole page when it starts with `<!doctype html>`, else flow
content; `whatwg.check_as(src, .Phrasing)` (or `.Items`, `.Page`) says which. It reads strictly, as
templates are read: attribute values quoted, elements closed in order. `d.check()` checks a
parsed document as the parser repaired it.

```blood
let problem = whatwg.check("<div>\n<p>\n<div>x</div></p></div>")
// .Some(whatwg.Problem { line: 3, reason: "<div> can't stand here: this holds phrasing content" })
```

### Templates as lenses

Every template reads back what it renders: `@derive(whatwg.Template)` (and `Inline`, `Item`,
`Document`) also derives `whatwg.Extract`, whose `extract_at` matches a page against the template
and reads the struct from what its holes captured.

```blood
@derive(whatwg.Template)
@whatwg.Template(src: """
    <article><h2>{{title}}</h2>{{#if draft}}<p class="draft">Draft</p>{{/if}}
    <ul>{{#each tags as t}}<li>{{t}}</li>{{/each}}</ul></article>
    """)
pub struct readme.Card {
    title: str
    draft: bool
    tags: Vec<str>
}

let card = readme.Card { title: "Lenses", draft: true, tags: ["html", "blood"] }
let page = whatwg.render(card).into_str()
let back = whatwg.extract<readme.Card>(page)    // .Some(card), field for field
```

The template is parsed as a page is (with markers for its holes and blocks), so it's compared with
the page after the same repairs. An element matches an element of its name that has the
template's attributes; text matches text, whitespace runs matching any; a hole captures the text
in its place (the shortest that lets the rest match), or all of an element it's the whole content
of; `{{#each}}` repeats while it can, `{{#if}}` tries its first branch, then the second, and
`{{#match}}` its cases in order. A nested template is matched where its hole is.

Fields come back by type: a `str`, an `html.Url`, a number; a `bool` from `{{#if}}` or a
boolean attribute; an `Option` from `{{#if x as v}}`; a `Vec` from `{{#each}}`; an enum from the
`{{#match}}` case (or `{{else}}`) or the attribute value; structs, nested templates or not; an
`html.Html` as the text it held, escaped. A template whose fields can't all be read from a
page (a `Map`, an enum with payloads) reads as `None`.

A fragment template reads from what node `node` holds: `whatwg.Extract.extract_at<T>(d, node)`
(`whatwg.extract` reads a fragment from the body, an `whatwg.Item` from the list it's given).

### Templates for other packages

Another package's deriver can make templates of its own traits, with whatever it adds (the
`tailwind` package's checks a template's Tailwind classes and gives it their CSS):

- `whatwg.template_items(mut b, s, kind, attrs)` is what `@derive(whatwg.Template)` writes, for
  the struct being derived: the impl of the kind's trait (`kind` is a `whatwg.Content`: `.Flow`,
  `.Phrasing`, `.Items` or `.Page`), of `whatwg.Lens` and of `whatwg.Extract`, checked and refused
  the same way. `attrs` is a `whatwg.TemplateAttrs`, read from the deriver's own attribute (a
  deriver sees only its own trait's attributes). Its trait names those traits in its
  `@deriver`'s `uses`, and their impls in its `outputs`; its name isn't one of theirs
  (`Template_for_Card` would be written twice).
- `whatwg.template_classes(src)` is the classes a template writes out: the words of its `class`
  attributes, each once. A word a hole is part of (`tone-{{tone}}`) isn't one, and the words beside
  a hole are (`class="px-2 {{tone}}"` has `px-2`).
- `whatwg.template_classes_of<T>()` is those of template `T` and of the templates it holds, at any
  depth, from `T`'s lens (`whatwg.spec_classes(spec)`).

```blood
@deriver(app.derive_card, attrs: whatwg.TemplateAttrs, uses: [whatwg.Item, whatwg.Lens, whatwg.Extract], outputs: ["impl whatwg.Item for {T}", "impl whatwg.Lens for {T}", "impl whatwg.Extract for {T}"])
pub trait app.Card {}

pub fn app.derive_card(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused } {
    let t = whatwg.TemplateAttrs { src: std.meta.attr_str(std.meta.def_attrs(s, s.target), "src", "")? }
    let b = std.meta.builder(s)
    let items = whatwg.template_items(mut b, s, .Items, t)?
    std.meta.items(b, items)
}

let classes = whatwg.template_classes("<p class=\"px-2 {{tone}} tone-{{tone}}\">{{x}}</p>")  // ["px-2"]
```

## Stylesheets

### `@derive(whatwg.Stylesheet)`

CSS on a struct, which the compiler reads and checks, as it does templates:

```blood
@derive(Copy, whatwg.Stylesheet)
@whatwg.Stylesheet(src: """
    :root { --accent: #b52a20 }
    nav a:hover, .note[hidden] { color: var(--accent) }
    #status[data-kind=busy] .dot { animation: pulse 1s infinite alternate }
    @keyframes pulse { to { opacity: .25 } }
    @media (max-width: 720px) { nav { display: none } }
    """)
pub struct readme.Style {}

let css = readme.Style.css()                  // ":root{--accent:#b52a20}nav a:hover,..."
let classes = whatwg.classes_of<readme.Style>() // ["note", "dot"]
let ids = whatwg.ids_of<readme.Style>()         // ["status"]
```

`css()` is the stylesheet without comments, with its spaces collapsed: what a server serves as
a file of its own (a Content-Security-Policy without `'unsafe-inline'` takes no `<style>`).
`classes()` and `ids()` are the names its selectors use, so that a program can hold its pages
to them. The deriver refuses, naming the line:

- a selector naming an element, attribute, value, pseudo-class or pseudo-element that isn't
  one: `artcle`, `p[href]`, `input[type=bogus]`, `[aria-pressed=maybe]`, `a:hovr`, `p::befor`.
  Elements are `spec.blood`'s HTML, SVG and MathML ones, and custom elements. An attribute
  without an element is a global one (`[hidden]`, `[data-kind]`, `[role=group]`); one that's an
  element's own goes with the element (`input[type=range]`). `:not()`, `:is()`, `:where()` and
  `:has()` are checked within;
- a property that isn't one (`colr`), with or without a `-webkit-` or `-moz-` prefix, and one
  without a value;
- `var(--name)` of a custom property that no rule sets, unless it gives a fallback
  (`var(--name, 0)`), and an animation that no `@keyframes` names;
- a media query that `whatwg.is_media` doesn't read; at-rules but `@media`, `@supports`,
  `@container`, `@layer`, `@keyframes` and `@font-face` (no `@import`: it'd load more);
  rules inside rules; braces, strings and comments that aren't closed.

Values aren't checked against their properties. `whatwg.read_sheet(src)` reads a stylesheet
at run time, by the same rules: a `whatwg.Sheet`, or a `whatwg.BadSheet` with the line and
the reason.

## Testing

```sh
blood test
blood check && blood lint
```

| File | Covers |
|---|---|
| `whatwg_tests.blood` | `whatwg.text` and `whatwg.line`, references, tags, a rendered page's id problems |
| `parse_tests.blood` | The tree: head and body, implied end tags, void elements, raw text, tables, SVG and MathML, queries |
| `select_tests.blood` | Selectors: types, ids, classes, attributes, combinators, pseudo-classes, what isn't one |
| `extract_tests.blood`, `extract_refusal_tests.blood` | `@derive(whatwg.Extract)`, and what it refuses (on a schema built in the test) |
| `stylesheet_tests.blood` | `@derive(whatwg.Stylesheet)` and `whatwg.read_sheet`: the CSS written, the names, and what's refused |
| `clean_tests.blood` | `whatwg.clean` and policies: what's kept, what goes, where content fits, that the result checks |
| `check_tests.blood` | `whatwg.check`, `whatwg.check_as` and `d.check()` |
| `corpus_tests.blood` | `whatwg.text` of each file in `fixtures/corpus` against `fixtures/expected`, its reviewed output |
| `write_tests.blood` | URLs, escaping, trusted markup |
| `template_tests.blood` | Templates: holes, blocks (`each`, `if` on a `bool` or an `Option`, `match`), nesting, escaping, documents, tables, forms, media, scripts |
| `template_refusal_tests.blood` | What templates refuse, with the deriver run on a schema built in the test |
| `lens_tests.blood` | Templates reading back what they render: lists, nested templates, options, enums, tables, pages |
| `readme_tests.blood` | This README's examples |

The committed corpus holds items from the Rust and Go blogs (licensed for redistribution), three
web pages and eight files of edge cases. More documents can go in the gitignored
`fixtures/local/corpus`, and the tests check them as well. When `whatwg.text` changes,
`HTML_WRITE_EXPECTED=1 blood test corpus_tests.blood` writes the expected text afresh; review the
diff before committing it.
