# AI Route

The image model paints. HTML writes. Image models still misspell names and drift between revisions, so keep the project name, headline and any numbers out of the generated image.

## 1. Find the idea

Write one sentence: "The picture shows ___ because this project ___." If the second half could describe other projects, find a more specific idea. Start from the project's domain, its name, or what changes for the user.

## 2. Generate the artwork

Ask for a 2:1 landscape image, or the nearest wide ratio the tool offers; the card crops to fill. Adapt this prompt:

```text
Wide landscape artwork for a software project's link card.
Subject: <the concrete scene or object, and what it is doing>
Medium: <linocut, gouache, technical illustration, paper collage, photograph...>
Composition: subject in the right half; left half calm and <dark|light> for text added later
Palette: <two or three colors, named>
No text, letters, numbers, logos, watermarks or interface elements.
```

Name a medium. Without one, models fall back to glossy 3D and blue-purple neon. Describe a style by its qualities, not by a living artist's name. Do not use someone else's artwork as an input unless its license allows it.

Only send the image tool material that is allowed to leave the project. For a private repo, describe the idea without internal names or data.

## 3. Set the type

Save the artwork beside the card source, for example `docs/social-preview-art.jpg`, and point `assets/art.html` at it. The template lays a gradient under the text; adjust it until the text is easily readable over the busiest part it covers.

Use JPEG for painted or photographic art, sized near 1280×640, to keep the source small. If the rendered PNG is over 1 MB, simplify the art (less grain and texture) or render to a `.jpg` path.

## 4. Revise

- Wrong words, size or position: edit the HTML. Do not regenerate
- Wrong picture: change one part of the prompt, and keep the rest identical
- Lettering or logos in the art: regenerate or crop. Do not cover them with a box

Keep the final prompt in a comment in the card's HTML so the art can be revised later. Leave out anything private.

## When the user wants the text in the image

If they want lettering painted as part of the art, quote the exact text in the prompt, then check it letter by letter at full size. Set it in `assets/art.html` with the text block removed, so the same size checks run.
