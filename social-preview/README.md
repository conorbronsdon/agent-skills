# Social Preview

Makes the 1280×640 card people see when a repo link is shared, and keeps it honest. The skill reads the project, picks something only that project could show, renders a card, checks it, and walks through publishing it. Run with `/social-preview`, or ask your agent to "refresh this repo's social card".

![A card this skill made for this collection, showing the output of ./install.sh list](../docs/social-preview-example.png)

| Route | Good for | Needs |
|---|---|---|
| HTML | Tools with real output, code, data or a screenshot to show | Python 3.9+ and Chrome, Chromium or Edge |
| AI | Personas, reading lists and ideas with nothing concrete to show | The same, plus an image tool in your agent |

On the AI route the image model paints the artwork and HTML sets the words, so names and claims stay exact and a copy edit does not need a new image.

`/social-preview audit` changes nothing. It reports which cards are current, stale, generic or missing.

## The script

```sh
python3 scripts/card.py render card.html card.png
python3 scripts/card.py sheet sheet.png card.png other-card.png
```

`render` refuses to write a card when text runs outside the safe margin or its box, an image is missing, a template placeholder is left, or the file is over GitHub's 1 MB limit. It cannot tell whether a claim is true or the design is any good. The skill has the agent check those by eye.

GitHub has no API for setting the card, so the last step is a browser upload. See [references/publish.md](references/publish.md) and [SKILL.md](SKILL.md) for full instructions.
