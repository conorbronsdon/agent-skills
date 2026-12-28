---
name: social-preview
description: Create, refresh or audit the social preview image (GitHub repo card, Open Graph image, link card) for a project. Use when asked for a repo cover, social card or og:image, or when a card shows an old name or claim.
argument-hint: "[create|refresh|audit] [html|ai]"
---

# /social-preview: Repo Cards That Show the Project

Make a 1280×640 card that says what a project does and shows something only that project could show. Two routes share one renderer and one set of checks:

- **HTML**: type and artwork built in HTML/SVG, rendered by headless Chrome. Exact text, no image model, cheap to revise.
- **AI**: an image model paints the artwork, then HTML sets the text on top, so the name and claim are never misspelled.

**Input:** `$ARGUMENTS` may name a mode (`create`, `refresh`, `audit`), a route (`html`, `ai`) and a project path. Default to the current project; create a card if it has none, and refresh it otherwise.

## When to Use

- A repo has no card, so links show GitHub's automatic one
- The project was renamed, or its card makes a claim the README no longer makes
- A set of repos needs a consistent look, or an audit of which cards are stale

Skip it for README demos (record one instead), app icons, and video thumbnails.

## Step 1: Read the project

Read the README, manifests and docs, then look at the images already in the repo, including the current card. The live card can differ from the committed file, so fetch it too (see [references/publish.md](references/publish.md)). Write down:

1. The exact current name
2. What it does for whom, in the reader's words
3. The best **proof**: real command output, a before/after pair, a real screenshot, a result file
4. The source file for every claim you might print

Run the tool to get its output when that is safe and quick. Otherwise quote output from the README, tests or fixtures. Never invent output. Trim it if needed, but keep the remaining lines as they were.

For `audit`, stop here and report each card as **current**, **stale** (wrong name or claim), **generic** (fails Step 5's swap test) or **missing**, with the evidence. Judge the live card, and say if the committed file differs or does not exist. If you cannot reach the live one, call it unverified. Change nothing.

## Step 2: Choose the route

Follow the user's choice if they gave one. Otherwise:

| The project's best proof is | Route |
|---|---|
| Text, code, terminal output, data or a diagram | HTML |
| A real interface or existing brand art | HTML, with that image placed in the card |
| An idea, mood or metaphor with nothing concrete to show, such as a persona or a reading list | AI |
| Unclear | HTML |

The AI route needs an image tool in the current agent. If there is none, say so and offer HTML; do not claim an image was generated. If the tool charges per image, tell the user before the first one unless they already chose this route.

## Step 3: Write the copy

- One name, one headline, and at most one supporting line
- Lead with the outcome, not the mechanism
- Copy numbers exactly, with their unit and scope. Leave out counts that change often, since the card will go stale
- If the text does not fit, cut a line. Do not shrink the type
- Avoid "all", "any" and "complete" unless the repo supports the claim

## Step 4: Build it

Copy a starting point from `assets/` into the project, usually as `docs/social-preview.html`, and keep that source beside the PNG so the next edit is a text change.

- `assets/proof.html`: text on the left, real output or a before/after panel on the right
- `assets/art.html`: full-bleed artwork with the text on top, for the AI route or a screenshot

These are starting points. Change the layout, palette and type to suit the project. Keep shared elements, such as a footer, when the repo belongs to a family of cards.

**AI route:** read [references/ai-route.md](references/ai-route.md) for the prompt and how to handle the text.

Render from the skill directory:

```sh
python3 scripts/card.py render PROJECT/docs/social-preview.html PROJECT/docs/social-preview.png
```

The script needs Python 3.9+ and Chrome, Chromium or Edge (set `CHROME` to a specific binary). It refuses to replace a file unless you pass `--force`; use that only once the user has asked to replace the card. It fails when text leaves the 40px safe margin, spills out of its box, or an image did not load, and when the PNG is not 1280×640 or is over GitHub's 1 MB limit.

## Step 5: Look at it

A passing render is not a good card. Open the PNG, then a thumbnail:

```sh
python3 scripts/card.py sheet /tmp/sheet.png PROJECT/docs/social-preview.png OTHER/docs/social-preview.png
```

Check each of these:

- **Swap test:** put another project's name on it. If it still works, it is generic. Replace the artwork with proof
- Name and headline are readable in the thumbnail, and the name is dominant
- Every word and number matches its source from Step 1
- No filler: placeholder bars, fake dashboards, node webs, glowing orbs, robots or brains
- AI artwork has no stray lettering, logos or malformed objects

Fix one thing at a time and render again. Show one strong candidate unless the user asked for options.

## Step 6: Publish

Making the file is not permission to publish it. Commit or upload only when the user asked for that. GitHub has no API for setting the card, so read [references/publish.md](references/publish.md) for the upload and the check that it worked.

Report the file path, the route used, the final text, where each claim came from, and whether the card is live or only saved.
