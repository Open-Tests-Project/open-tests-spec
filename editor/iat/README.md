# The test editor, as a web page

A page that writes a test file for the IAT apps, or opens one and says what
is wrong with it. It is a static page: no server, no account, no build step.
What a researcher types and the pictures they add stay in their browser.

It does what the editor inside the apps does, by the same rules, with more
room: every text of the test on one page, examples to start from, and the
trial screen in small beside the form, showing the test as a participant
will see it.

## How it is held to the apps

What a test file must be, and what an editor makes of each step, is written
once for every platform: [`../../iat/spec.md`](../../iat/spec.md), with the cases
in [`../../iat/cases/`](../../iat/cases/). `core/` is the JavaScript twin of the
Swift and Kotlin cores, and its tests play every one of those cases:

    cd editor/iat
    node --test

- `test/definition-cases.test.js`: every file of `definition-cases.json` is
  accepted or refused, with the problems the case names.
- `test/draft-cases.test.js`: every case of `draft-cases.json`, step by
  step, with its issues and the file it gives; and every name with the id
  made from it, every typed list with its words.
- `test/beyond-cases.test.js`: what the cases do not hold (the size limit of
  a file, a picture the device cannot draw, speed with 6 MB of pictures).
- `test/picture-maker.test.js`, `test/words.test.js`,
  `test/tokens-css.test.js`: the page's own parts.

Node 20 or later, and nothing to install.

## What is where

```
index.html          the page
app.js              shows a test being written and hands every change to core/draft.js
preview.js          the trial screen in small
words.js            every sentence the page says for an issue or a problem
picture-maker.js    a picked picture becomes the file a test keeps: 720 pixels at most, PNG or JPEG, 1 MB at most
style.css           the layout; it names no colour of its own
tokens.css          the colours and sizes, made from ../design/open-tests.tokens.json
tools/tokens-css.js makes tokens.css
core/               the rules, with no page in them: they run in a browser and in Node
  definition.js     reading and checking a test file or a study file
  draft.js          a test being written: the steps, the issues, the file to save
  shape.js          which fields a file must hold, and of what kind
  text.js           ids, language codes, the id made from a name, the words of a typed list
  base64.js         pictures as the file holds them
test/               the tests
test-support/       what the tests share
```

## Trying it

The page reads the blank tests and the examples from `../../iat/`, so it is
served from the top folder of this repository:

    python3 -m http.server 8000
    # then open http://localhost:8000/editor/iat/

## Colours

The page takes every colour from the design tokens the apps share
([`../../design/`](../../design/)). After a change to the tokens file:

    node editor/iat/tools/tokens-css.js

and both files are committed together; a test fails when they differ.

## Where it is served

GitHub Pages serves this repository as it is, from the `main` branch and
its root, so the page is at
<https://open-tests-project.github.io/open-tests-spec/editor/iat/>. The page
reads its examples from `../../iat/`, which is why the whole repository is
served and not this folder alone. It has a folder of its own under
`editor/` because another test will have an editor of its own beside it;
`editor/index.html` lists them. `.nojekyll` at the root asks GitHub to
serve the files untouched.

## Known limits

- Study files are read and checked, but the page edits the test inside one
  and downloads a test file: the study's own settings are not kept.
- A file that is refused is reported, not opened for repair.
- The blocks and the scoring are those of the kind of test, as in the apps'
  editor; a test with other blocks is written by hand.
- Names in other scripts than the Latin one give no id here (the iOS app
  turns them into Latin letters); the id is then typed by hand.
- The page is in English.
- Nothing is kept between visits: a test not downloaded is lost when the
  page is closed, and the browser asks before that happens.
