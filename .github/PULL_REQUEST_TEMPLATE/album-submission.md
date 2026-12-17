## Album submission

- Band / album ID:
- Visual group ID:
- Album title:
- Scope / track count / duration:
- Commission or invitation link:
- Preview-or-PR choice: the owner was asked after local render/verification and
  chose **PR** on YYYY-MM-DD. (A PR choice is not merge/publish/upload approval.)

## Render and verification

- [ ] One album only in this PR; no direct-to-main album changes.
- [ ] Album/track docs validate: `uv run python -m clangor_visualis_machina.registry`
- [ ] Every member could leave a school note, and any declined direction was settled with
      that member (spec §1.10).
- [ ] Member memory and the who-did-what page are up to date:
      `uv run python -m clangor_visualis_machina.school`
- [ ] One Studio performance score per track, or committed deterministic bespoke
      render script with the reason Studio cannot express the album.
- [ ] `cover.jpg` included from the chosen cover direction; no text/logos/real people.
- [ ] Scene painters/visual styles included or deliberately reused; every scene
      slug resolves in the player registry.
- [ ] Deterministic double render: identical file hashes across two renders.
- [ ] Audio QA passes for every movement (`audio-qa.json` reviewed).
- [ ] Preview sheets rendered for every movement; representative sheet eyeballed.
- [ ] Visual audit passes for every movement, no violations.
- [ ] Local player visibility verified: stale catalog cache refreshed, album
      installed into the player data root, library reopened, title visible.
      (`cvm tracks` enumeration alone is not enough.)
- [ ] Discographies, changelog, counts/tests, catalog/native registration, both
      catalog-index copies, and fixture staging updated where the route requires.
- [ ] `rendered = true` only if a verified archive exists and is registered;
      otherwise the publish step still needed is named below.
- [ ] No bundled archive/cover overwritten; no public release asset uploaded
      before merge approval.

## Results

<!-- Paste commands and results: registry, render hashes, audio QA, audit,
     player visibility, targeted tests, full gate. -->

## Publish step still needed

<!-- Studio publish workflow after merge, or separately approved exact-hash
     upload. Include expected archive/cover names, sizes, and SHA-256 pins when
     known. -->

## Rights

- [ ] I dedicate this original media contribution to the public domain under
      CC0 1.0 and have the rights to do so. Code changes are MIT.
