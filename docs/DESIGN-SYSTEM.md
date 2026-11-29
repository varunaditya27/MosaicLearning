<div align="center">

# Design system

The look of the web app and the rules behind it. Status: in use.

</div>

The identity is one idea: every kind of material is a coloured tile, and its colour follows it everywhere. Notes and explanations are yellow, quizzes coral, slides blue, videos mint. The four tiles are the logo, the landing page and the cards, buttons and chips in the app. The light theme is the only theme.

## Tokens

All tokens live in `frontend/styles/tokens.css`. No stylesheet uses a raw colour, and a literal size is a bug.

| Group | Tokens | Rule |
|---|---|---|
| Colour | `--color-paper`, `--color-ink`, the four `--kind-*` colours and their `-edge` colours | A kind colour means one kind of material and nothing else |
| Boundaries | `--color-line` for the outline of a control, `--color-rule` for a divider | A control's outline is at least 3 to 1 against its surface, so it uses `--color-line` |
| Type | `--font-display` (Lexend), `--font-body` (Figtree), `--font-hand` (Caveat, used rarely) | Three weights only: 400 for text, 600 for labels and controls, 700 for display |
| Display sizes | `--display-hero`, `--display-xl`, `--display-l`, `--display-m` | The hero size also follows screen height, so it never pushes the page below the first screen |
| Radius | `--radius-2xs` to `--radius-card` | Chips and glyphs 6 to 10, controls 14, tiles 20, cards 24 |
| Lift | `--lift-0` to `--lift-4` | The hard edge under a tile or button: pressed 1, glyph 3, control 5, tile 8, frame 10. Hover adds 2 |
| Motion | `--dur-*`, `--ease-*` | Only `transform` and `opacity` move. Every animation has a reduced-motion version and the content is visible without script |

## Components

- Buttons: `primary` (ink), `kind` (the colour of the nearest `.kind-*`), `paper`, `secondary`. A control is at least 44px tall. While its work runs a button is `busy`: disabled, and its label says what is happening (Saving…, Joining…).
- Tiles and cards carry their kind colour, a label and one action. A card inside a card is never used.
- `Glyph` and `GlyphTile` are the icons: round-capped strokes on a 24 grid. A glyph never stands alone; words beside it carry the meaning.
- `EmptyState` is the one screen for nothing here, finished, or failed. It pairs a drawn scene from `Art` (the mosaic, a missing tile, done, listening, broken) with what happened and what to do.
- `Notice` is a message with its actions, with a warning or info glyph. `Failed` is a `Notice` for a part of a page that did not load, with Try again. A part that failed reloads by itself when the device comes back online.
- Every page that loads data shows a grey skeleton while it loads, `Failed` or `EmptyState` if the load fails, and an `EmptyState` when there is nothing yet. A missing item (404) gets a way back, not Try again.
- `Offline` is a strip under the header while the device has no connection.
- The signed-in header: the pages as pills with an icon each, the current one filled, and the account as initials in a tile that opens a small panel (the account, a student's class and answer language, Sign out). On a phone the pills become a tab bar, icon over label.
- A review puts the material in the main column and the decision in a panel beside it that stays in view; on a phone the decision comes first.

## Voice

- Sentence case everywhere. Plain verbs, no filler.
- What a teacher makes is material. What they upload is a lecture. The words in it are the lecture text.
- A button says what it does and keeps its name through the flow: Send to my review queue, Delete results, Keep it.
- A quiz mark is Correct answer or Your answer, with a glyph, never colour alone.
- An error says what happened and what to try, and does not apologise.

## Accessibility

- Text contrast is at least 4.5 to 1 and the worst pairing today is 5.46 to 1. Control outlines are at least 3 to 1.
- Every page has a skip link and a main landmark. Focus is always visible.
- Moving content stops under reduced motion, and the landing page is complete without script.
- Desktop and tablet are designed. Phones get a tab bar for the pages and single-column layouts, and no page scrolls sideways.
