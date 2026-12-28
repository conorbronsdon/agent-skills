# Publishing a Card

## GitHub repository card

GitHub has no API for setting this image. It lives in the repo's **Settings → General → Social preview** and needs an admin.

**By hand:** open the page, choose **Edit → Upload an image**, and pick the PNG.

**With a browser tool in a signed-in session:** find the file input in the Social preview section and attach the PNG to it directly. Do not click Edit or "Upload an image": that opens the operating system's file picker, which browser tools cannot see. The upload applies as soon as the file is attached; there is no save button.

Committing `docs/social-preview.png` does not change the live card, and uploading does not commit it. Do both, or say which one is missing.

## Check it

```sh
gh api graphql -f owner=OWNER -f repo=REPO -f query='
  query($owner:String!,$repo:String!){repository(owner:$owner,name:$repo){
    usesCustomOpenGraphImage openGraphImageUrl}}'
```

`usesCustomOpenGraphImage` only proves that some custom card is set. When replacing a card, also download `openGraphImageUrl` and look at it, since the old image would pass too. A new image can return errors for a while after upload. Wait and check again before uploading a second time.

Sites that already showed the link keep their own cached copy and may show the old card for days.

## Website card

Serve the image from a public absolute URL and set `og:image`, `og:image:width`, `og:image:height`, `og:image:alt` and `twitter:card` (`summary_large_image`). Many sites prefer 1200×630: pass `--size 1200x630` to both `render` and the card's own CSS. Change the filename when the image changes, so caches pick it up.
