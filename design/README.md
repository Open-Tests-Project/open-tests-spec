# The colours and sizes the apps share

`open-tests.tokens.json` names every colour and size of the project's apps by
its role, in the Design Tokens Format Module 2025.10 of the Design Tokens
Community Group (designtokens.org). An app or a web page refers to a role
by its name and takes its value from this file, so that a value changes here
and nowhere else. No app reads the file yet: the iOS apps are the first to
follow.

**The names are settled; the values are a starting point.** Those of the
instrument, the interface and the sizes are what the iOS apps used in
December 2026; the colours of the mark and of the projects are new. All
are expected to change when a designer has looked at the apps. A value can change freely. A name is
changed only together with everything that uses it.

## The roles

**instrument**: what a participant answers on, which is the trial screen of
the IAT and the sheet of trail making. It is light on every device,
whatever the device is set to, so that every participant sees the same;
each role has one value.

| Name | What it is |
| --- | --- |
| `page` | the background of a trial screen, the paper of a sheet |
| `ink` | stimulus words, category labels, the circles' outlines and labels |
| `attribute` | IAT: the labels and words of the attribute categories |
| `error` | the mark of a mistake |
| `on-error` | trail making: the label of a circle filled with the error colour |
| `reached` | trail making: the fill of a circle that has been reached |
| `line` | trail making: the line drawn so far |
| `return` | trail making: the outline of the circle to come back to |
| `outline` | the edge of the sheet, the dashed edge of the IAT's answer areas |
| `answer`, `on-answer` | IAT: the fill of the two answer areas, and the words on them; Decision Tasks: the two options of a choice |

**mark**: the three bands every project carries: the project's own colour
above, a white band, navy below. They come from the organisation's picture.

| Name | What it is |
| --- | --- |
| `ground` | the lower band, navy, the same for every project |
| `band` | the white band between the two; in an app's icon, the white line and the sign |

**project**: one group a project: `hub` (the project's own pages, which are
about all of it), `iat`, `trail-making`, `decision-tasks`. A page made for one test, such as
the IAT's editor on the web, has that test's colour. A later project gets a group of
its own. The colours of the projects are one colour turned to other hues,
so that they read as a family.

| Name | What it is |
| --- | --- |
| `mark` | the project's colour in the upper band of the mark |
| `accent` | the same hue for buttons, links, the tint of controls and what is chosen, with a `light` and a `dark` value; never on the instrument |
| `icon` | an app's icon: `band`, the band above the white line, and `field`, the field under it where the sign is; trail making also has `trail`, the line that joins its circles |

## The mark and the icons

Decided by the owner on 24 December 2026, "for now": the project's picture
stays as it is, and an app's icon is built like it. A band of the project's
colour, a white line, a field, and the test's sign in white on the field.

| Picture | What it shows |
| --- | --- |
| [`icons/project.svg`](icons/project.svg) | the project: maroon, the white band, navy; no sign |
| [`icons/iat.svg`](icons/iat.svg) | the IAT: a teal band, a grey field, three white dots, evenly spaced about the middle (180 of 1024 from one centre to the next); until December 2026 they sat a little left and unevenly |
| [`icons/decision-tasks.svg`](icons/decision-tasks.svg) | Decision Tasks (chosen on 25 December 2026): an ochre band, the navy field of the mark, and two white cards of the same size, the two options of a choice, one filled and one empty. The band is brighter than the `accent`, because the plain ochre looks brown on a small icon |
| [`icons/trail-making.svg`](icons/trail-making.svg) | trail making: a green band, a navy field (the colours of its Android icon of 2011), and the white circles 1, A and 2 joined by the trail |

    python3 design/icons/make_icons.py --png

draws them from the tokens file: every colour is a token, every measure is
in the script, on a square of 1024. The pictures are full squares, because
each platform cuts its own corners; an Android adaptive icon keeps the sign
inside the middle 61%. No typeface is used: the labels 1, A and 2 are shapes
drawn in the script, so every platform draws the same ones. The `.png` files
are the same pictures at 1024 by 1024, for where an SVG cannot go. Trail
making's `accent` is its icon's green, a step lighter, so that a button is
not almost black.
On a dark screen its large buttons keep the `light` accent, with the `light`
`on-accent` for their words, so that they stay close to the icon; the `dark`
accent is for links, small text and controls (chosen on 28 December 2026; on
the iPhone from build 3, on Android not yet).

A page of the project on the web carries the band and the white line of its
icon across its top, as the IAT's editor does.

The list of editors (`editor/index.html`) belongs to the project and to no
one test, so it carries the strip of the common design instead: the navy
and the three projects' colours side by side, and a trail of seven white
discs joined by one line. The line is drawn once when the page opens, in
under two seconds, and then nothing moves; where the device asks for less
motion it is whole from the start. A page someone works on, like the IAT's
editor, keeps a still band.

**interface**: everything around the instrument (start, instructions,
result, settings, the editor) and the web page. It follows the device, so
each role is a group with a `light` and a `dark` value. On iOS and Android
the page, the text and the separators are the system's own; their values
here are for the web.

| Name | What it is |
| --- | --- |
| `on-accent` | text on a button filled with a project's accent |
| `page`, `grouped`, `raised` | backgrounds: plain, behind the cards of a form, a card |
| `text`, `text-secondary` | text; captions, footers and hints |
| `border` | separators and the edges of fields |
| `warning`, `positive` | the sign beside what is still to put right, and the sign that nothing is |

**size**: the sizes of the instrument, before the system's text size and
before the enlargement of a tablet. A size of 1 px is 1 point on iOS, 1 dp
on Android and 1 CSS pixel.

## Two rules the file keeps

- **Colour is never the only sign.** The attribute green is repeated by the
  labels' places; a mistake is a cross as well as red; a warning comes with
  a sentence.
- **Every colour that is read says what it is read on**, and the least
  contrast it must have there (WCAG 2), under `$extensions` →
  `org.open-tests-project` → `contrast`.

## The check

    python3 design/check_tokens.py --table design/open-tests.tokens.json

holds the file to its shape (the types used here are color, dimension and
number; names may not begin with `$` or hold `.`, `{` or `}`), to each
colour's `hex` saying what its `components` say, and to every contrast it
declares. It needs nothing but Python.

## Not in the file yet

The roles of type (label, stimulus, counter, instruction, button), which map
to each platform's own text styles, and where the parts of a trial screen
sit. Light and dark are written here as two tokens of a group, because the
format itself has no notion of them.
