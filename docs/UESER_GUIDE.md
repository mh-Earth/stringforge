<div align="center">
<!-- <img src="../assets/icon/icon_128.png" alt="STRINGFORGE icon" width="80" height="80"/> -->
<img src="../assets/banner.svg" alt="STRINGFORGE — Engineer Your Strings" width="100%"/>

# How to use STRINGFORGE

*A plain walkthrough of every tab and every feature — not a developer or install guide.
For installation and architecture, see [`README.md`](README.md).*

</div>

---

## Contents

1. [Starting the app](#starting-the-app)
2. [The window, at a glance](#the-window-at-a-glance)
3. [Dashboard](#dashboard)
4. [Name & Text Generator](#name--text-generator)
5. [Number Generator](#number-generator)
6. [Phone Number Format Generator](#phone-number-format-generator)
7. [Date & Year Generator](#date--year-generator)
8. [Alphanumeric Generator](#alphanumeric-generator)
9. [Password Test Data Generator](#password-test-data-generator)
10. [Custom Pattern Builder](#custom-pattern-builder)
11. [Combination Generator](#combination-generator)
12. [The Results panel (every tab)](#the-results-panel-every-tab)
13. [When a run is too large: the safety guard](#when-a-run-is-too-large-the-safety-guard)
14. [History](#history)
15. [Settings](#settings)
16. [Plugins](#plugins)

---

## Starting the app

```bash
python main.py
```

The window opens maximized. Every feature below lives behind the vertical list on the
left — click a name to switch tabs; your place in each tab is kept while you work in
another.

## The window, at a glance

<p align="center">
  <img src="../assets/preview_dashboard.svg" alt="STRINGFORGE window layout" width="100%"/>
</p>

Every generator tab follows the same two-pane shape you see above: a **parameters
panel** on the left (what to generate) and a shared **results panel** on the right
(what came out). Three buttons under the parameters do the work:

| Button | What it does |
|---|---|
| **Preview** | Shows the first ~20 results instantly, so you can sanity-check a pattern before committing to a full run |
| **Estimate** | Calculates how many results your current settings would produce, without generating anything |
| **Generate** | Runs the real generation. For small runs this fills the results panel directly; for large runs, see [the safety guard](#when-a-run-is-too-large-the-safety-guard) |
| **Cancel** | Stops a run in progress |

## Dashboard

The first tab you land on. It shows, at a glance:

- How many generators are currently loaded (built-in + any plugins)
- How many sessions are in your history
- How many presets you've saved
- Plugin load status (how many loaded OK out of how many found)
- A row of **quick-action buttons** — one per generator — that jump straight to that tab
- Your most recent generation sessions

Nothing here is interactive beyond navigation; it's a status/overview screen.

## Name & Text Generator

Builds word/phrase variants — case styles, separators, prefixes, suffixes, repeats —
the way you'd generate test usernames, display names, or labeled test accounts.

| Field | What it means |
|---|---|
| **Words / phrases** | One entry per line. Every line is run through every selected case style |
| **Case styles** | Tick any of: `as_is`, `upper`, `lower`, `title`, `alt` (AlTeRnAtInG, starts upper), `alt_lower` (starts lower), `swapcase` |
| **Separators to combine with extras** | Tick any of: *(none)*, `_`, `-`, `.`, `@`, *(space)* — used to join a word to an "extra" token |
| **Extra tokens** | One per line (e.g. years, numbers) — combined with your words on both sides (`word_extra` and `extra_word`) when "Combine words with extras" is on |
| **Prefixes / Suffixes** | Comma-separated text glued to the front/back of every variant |
| **Repeat each word N times** | Repeats the word itself (not the whole output) this many times before anything else is applied |
| **Combine words with extras** | Turns the extra-token combining above on/off |
| **De-duplicate output** | Drops exact repeats from the result set |

**Example** — word `Alex`, case styles `as_is`/`upper`/`lower`, separator `_`, extra
token `2026`, suffix `Test` → `AlexTest`, `AlexTest_2026`, `2026_AlexTest`,
`ALEXTest`, `ALEXTest_2026`, `2026_ALEXTest`, and the same again in lowercase.

## Number Generator

Plain numeric ranges — with step, fixed width, reverse order, or random-unique
sampling.

| Field | What it means |
|---|---|
| **Ranges** | One or more `START-END[:STEP]` ranges, comma-separated — e.g. `1000-1010` or `1-100:5, 500-510` |
| **Fixed digit width** | Zero-pads every number to this many digits (`0` = no padding) |
| **Reverse ordering** | Generates each range high-to-low instead of low-to-high |
| **Mode** | `sequential` (every number in order) or `random_unique` (a random sample with no repeats) |
| **Random count** | How many to sample, in `random_unique` mode |
| **Prefix / Suffix** | Text glued to the front/back of every number |

## Phone Number Format Generator

> Produces **synthetic placeholder test data only** — not real phone numbers, and not
> an enumeration tool. `X` in a template is a free digit slot; everything else
> (country code, dashes) is kept literally.

| Field | What it means |
|---|---|
| **Country preset** | A ready-made template: US `+1-XXX-XXX-XXXX`, UK `+44-XXXX-XXXXXX`, Bangladesh `+880-1X-XXXX-XXXX`, India `+91-XXXXX-XXXXX`, Generic international `+XX-XXX-XXX-XXXX`, or `Custom` to type your own |
| **Template** | Your own pattern — any number of `X` characters anywhere in the string |
| **Digit fill** | `sequential` (counts up through the X slots) or `random` |
| **Sequential start value** | Where counting begins, in sequential mode |
| **How many to generate** | Capped per run — see **Settings → Max phone format generate count** below |

## Date & Year Generator

Year and date ranges rendered in a choice of formats, with correct leap-year handling
(Feb 29 only appears for real leap years).

| Field | What it means |
|---|---|
| **Start year / End year** | The year range (inclusive) |
| **Every day of each year** | Off (default): one date per year, January 1st. On: every single day of every year in range |
| **Output formats** | Tick any of: `YYYYMMDD`, `DD-MM-YYYY`, `DD_MM_YYYY`, `YYYY.MM.DD`, `MM/DD/YYYY`, `MonYYYY` (e.g. `Jan1999`), `MonthYYYY` (e.g. `January1999`), `DD-Mon-YYYY`, `YYYY-only` |

Each date is rendered once per ticked format, so ticking several formats multiplies
your output accordingly.

## Alphanumeric Generator

Character-set-driven strings — PINs, codes, IDs — with explicit control over which
characters are allowed and which categories must appear.

| Field | What it means |
|---|---|
| **Character categories** | Tick any of: `upper` (A–Z), `lower` (a–z), `digits` (0–9), `symbols` (`!@#$%^&*()-_=+[]{};:,.<>/?`), `hex` (0–9, A–F) |
| **Extra custom characters** | Any additional characters to allow, beyond the ticked categories |
| **Excluded characters** | Characters to remove even if a ticked category would otherwise include them |
| **Minimum / Maximum length** | The output length range (equal values = a fixed length) |
| **Mode** | `random` (sample within the length range) or `sequential` (every possible combination, in order — guarded against absurdly large character-set/length combinations) |
| **Count** | How many to produce, in random mode |
| **Unique output** | Drops duplicates |
| **Require an uppercase / lowercase / digit / symbol** | Forces at least one character of that kind to appear in every result |

## Password Test Data Generator

> Generates **fresh synthetic samples** for testing password fields and policy
> validators. There is no password guessing, cracking, or leaked-credential handling
> anywhere in this tab.

| Field | What it means |
|---|---|
| **Sample kind** | `random` (character soup) or `passphrase` (real words joined by a separator, e.g. `Canyon-Nebula-Willow97`) |
| **Password length** | Target length, in `random` kind |
| **Words per passphrase** | How many words to join, in `passphrase` kind |
| **Passphrase separator** | The character placed between words |
| **Require uppercase / lowercase / digit / symbol** | Each ticked requirement is *guaranteed* to appear at least once (not just likely) |
| **How many samples** | Output count |
| **Unique output** | Drops duplicates |

Internally, every generated sample also gets a rough entropy estimate, a
character-distribution tally, and a duplicate check — useful if you're wiring this
into a policy-compliance test rather than just eyeballing the list.

## Custom Pattern Builder

The most powerful tab: build your own templates from scratch using placeholders and
variables. **No `eval()` or code execution is involved anywhere** — templates are
parsed by a fixed, safe syntax.

**The three things you fill in:**

1. **Pattern name** — just a label for saving/loading later.
2. **Template** — text with `{PLACEHOLDER}` tokens in it, e.g. `{TEXT}{YEAR}_{DIGITS}`.
3. **Variables** — one line per placeholder, `NAME = type:arguments`:

   | Type | Syntax | Example |
   |---|---|---|
   | List | `list:a\|b\|c` (or comma-separated) | `TEXT = list:Alex\|John\|David` |
   | Numeric range | `range:START:END[:STEP[:WIDTH]]` | `YEAR = range:2020:2026` |
   | Character set | `chars:SET:MIN[:MAX]` — `SET` can use `@upper @lower @alpha @digits @alnum @symbols @hex @hexupper`, combined with `+` | `DIGITS = chars:@digits:4:4` |
   | Fixed value | `fixed:VALUE` | `PREFIX = fixed:TEST` |

**Filters** — add `|filtername` (optionally `:argument`) after a placeholder to
transform its value, and chain as many as you like: `{TEXT|upper}`,
`{NUMBER|pad:5}`, `{TEXT|repeat:2}`. Available filters:

`upper` · `lower` · `title` · `capitalize` · `swapcase` · `alt` / `alt_lower`
(alternating caps) · `reverse` · `leet` (a→4, e→3, i→1, o→0, s→5, t→7; `leet:full`
adds more) · `pad:N[:CHAR]` · `rpad:N[:CHAR]` · `repeat:N` · `first:N` · `last:N` ·
`trim` · `nospace` · `prefix:TEXT` · `suffix:TEXT` · `remove:CHARS` ·
`replace:OLD=NEW`

**Buttons:**

| Button | What it does |
|---|---|
| **Validate** | Checks your template/variables for errors and shows the estimated output count |
| **Preview** | Shows the first ~20 results |
| **Generate** | Runs the full pattern (routed through the [safety guard](#when-a-run-is-too-large-the-safety-guard) if it's large) |
| **Save pattern** | Stores name + template + variables for later reuse |
| **Load selected / Delete selected** | Reload or remove a saved pattern from the list |
| **Export pack… / Import pack…** | Bundle all your saved patterns into one `.json` file to share, or load someone else's |

<p align="center">
  <img src="../assets/preview_custom_pattern.svg" alt="Custom Pattern Builder, with the large-result safety guard shown" width="100%"/>
</p>

## Combination Generator

Takes several separate lists and combines them — the "mix these datasets together"
tool.

| Field | What it means |
|---|---|
| **List 1–4** | A name and a comma-separated set of values for each list you want to combine (leave a list empty to skip it) |
| **Separators** | Comma-separated characters used to join items together (one combined result per separator) |
| **Combination method** | `product` (every item with every item — the full cartesian product), `zip` (pair items by position, stopping at the shortest list), or `cycle` (pair by position, looping shorter lists around) |
| **Output limit** | Stop after this many results (`0` = no limit) |
| **Remove duplicates** | Drops exact repeats |

**Example** — Text `Alex, John, David`, Years `2020, 2021, 2022`, separators
`_,-,.`, method `product` → 27 results: `Alex_2020`, `Alex-2020`, `Alex.2020`,
`Alex_2021`, … `David.2022`.

## The Results panel (every tab)

Whatever you generate lands in the same shared panel on the right, with:

- **Filter results…** — live text search over what's shown
- **Select all / Copy selected / Copy all** — standard clipboard actions
- **Remove duplicates** — de-dupes the current result set in place
- **Clear** — empties the panel
- **Export TXT / CSV / JSON** — saves the current results to a file in that format

## When a run is too large: the safety guard

If a run is estimated to produce more results than a configurable safety threshold
(or its size can't be estimated up front), STRINGFORGE won't try to hold it all in
memory. Instead, clicking **Generate** will:

1. Pop up a confirmation explaining the estimated size and the risk.
2. If you click **Yes**, ask you to pick a destination file.
3. Stream every single result straight to that file — the full set is always
   complete in the file, never truncated.
4. Show only a **preview** in the results panel: the first *N* and last *N* results
   (both the threshold and *N* are adjustable in **Settings**, below).
5. Record the run in **History**, including the export's file path and row count.

Clicking **No** cancels the run entirely — nothing is written or generated. This is
what actually prevents a huge request from exhausting memory and crashing the app.

## History

Three tabs, all backed by a local database:

| Tab | Shows | You can |
|---|---|---|
| **Generation sessions** | Every past run: when, which generator, how many results, and its parameters | Open the originating generator tab, or delete the entry |
| **Saved templates** | Every preset you've saved from a generator page | (view — load/delete happens from the generator page itself) |
| **Export history** | Every file ever written by Generate or the Results panel's export buttons | See the file path, format, and row count of each export |

## Settings

<p align="center">
  <img src="../assets/preview_themes.svg" alt="The three available themes: hacker, dark, light" width="100%"/>
</p>

| Setting | What it controls |
|---|---|
| **Theme** | `hacker` (neon green terminal look, the default), `dark` (a conventional neutral dark UI), or `light` |
| **Max phone format generate count** | The per-run cap for the Phone Number Format Generator |
| **Large-result safety threshold** | How many estimated results triggers the [safety guard](#when-a-run-is-too-large-the-safety-guard) |
| **Preview sample size (first/last N)** | How many results are shown on screen when a run streams to a file |
| **Data locations** | Where your database, saved patterns, and plugins live on disk (read-only display) |
| **About** | App name, version, and plugin API version |
| **Loaded plugins** | Every plugin found, whether it loaded successfully, and why if it didn't |

Every setting here takes effect immediately — no restart needed.

## Plugins

If any plugins are installed, their generators simply **appear as extra tabs** in the
sidebar alongside the built-in ones, with exactly the same Preview/Estimate/Generate
interface described above — there's nothing different to learn. A plugin that fails
to load is skipped silently (visible in Settings → Loaded plugins) and never prevents
the rest of the app from working. Installing or writing a plugin is a developer task,
covered in [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md), not here.

---

<div align="center">
<sub>STRINGFORGE — ENGINEER YOUR STRINGS.</sub>
</div>