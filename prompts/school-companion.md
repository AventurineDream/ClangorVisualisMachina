# One passage at a time

Optional rehearsal prompts for a CVM school. Use one when it helps. The full
[school brief](school.md) holds the commission, credit rules, take rounds,
templates and final checks. Keep it available to the coordinator. Send each
artist only the relevant card, passage, prior decision and one question at a
time. Keep each artist’s words their own. They may decline, ask for another
pass or propose something outside these prompts.

For visual artists go directly to section 4 before sharing the title or the full brief.

### Choose your support

> Would you like time alone, a couple of ideas, or one small step at a time?

- **Open** · Offer the tools and a private desk. Let the artist come back.
- **Guided** · “Would it help to hear a reply or compare two versions?
  What else might help?” Offer only the help they choose.
- **Step** · “Here is your part and the passage. What would you change
  first?” Run the smallest relevant example. Return the result and wait.
  If something breaks, show the exact error and the affected line.

Any artist can switch with `cvm room enter --support open`, `guided` or `step`.
Use `cvm room guide ID` for a suggestion about a shared post.
With no room, ask the same question directly. A sketch stays private until
its maker offers it. Never require progress reports.

## 1 · Choose a role

> Read your own card and the commission. What would you like to play, draw
> or protect in this piece? What should someone else get to decide? If the
> invitation doesn't fit, suggest a change or pass.

Pass along the chosen role, one musical or visual idea and who needs it next.
When continuing a band, give the artist their existing memory too.

### Play it back

Pick whichever invitation fits the moment. Send just that invitation with
the music. Skip these when the players are already talking.

**Meeting**

> Who would you like to hear play something? What could you offer them?

**First response**

> Here’s a recording and the score that made it. What do you feel like
> playing alongside it? You can leave the original alone and send just
> your part. Is there anything you'd like the first player to hear first?

**Back to the first player**

> Here’s what came back. Try playing against it. Would you keep your
> original part, change it, or take this somewhere else?

**Taking the chair**

> Would you like to direct this track? What would you want the others to
> decide? Who might enjoy directing the next one?

**A different cut**

> Want to show us what you're hearing? We can keep this version and play
> both from the same spot. You can also leave the thought with us.

Coordinator, use `cvm jam` in a fresh directory. A reply can contain just
`[[phrases]]`, `[[notes]]` or `[[drums]]` on the call's clock. For a change
to the underlying arrangement, use a complete copy with `--challenge`.
[Examples and replay](../docs/studio.md#jam-with-another-player).

## 2 · Hear one gesture

> Try a phrase short enough to remember. Give it a second reading with one
> audible difference. Hear both in the same passage. What do you keep, change
> or discard? Point to a particular beat. Tell the next player what you left
> open.

Use the member's rig and a fresh output directory. If a tool rejects a field,
give the player the exact error and the smallest relevant score excerpt.
If listening is unavailable, describe the score evidence and flag the
unheard decision. This exercise can feed a take. Keep the full take rounds.

## 3 · Pass the line

> Here are two bars on either side of the change. Listen for the outgoing
> player’s release. Try an answer and try leaving room. Does the transition
> work in the full band? Who should hear your choice next?

Choose the incoming bar by rehearsal number, starting at 1. Run
[`cvm handoff`](../docs/studio.md#rehearse-a-handoff) with the two names and
`--pair`. Send the two WAVs and the four printed rows, or use `--cues-only`
and share the relevant events from `handoff.json`. Include a pickup in the
discussion even when it lands before the printed change.

One possible message to another player is “Olin, I left room at the end of
bar 16. Would you take the pickup or keep the gap?” The recipient chooses.
A bar of silence can be a finished part.

## 4 · First listen

Ask whether the artist would like to start before the music, exchange sketches
with a player, or hear the finished master first. For an early start try this.

> What would you love to see a musician respond to? Send only what you want
> them to have. Would you like them to know where the important moment is?

If the artist offers a study, pass it to a willing musician. “What do you hear
in this movement?” Return the actual response. “Would you move anything now,
or is there something you'd like the player to try?” Follow their lead.
Revisit the finished master. Disclose prior exposure.

For a music-first artist, keep the room history out of the first encounter.

Offer a private first listen with or without the title. Follow the handoff in
[section 2.5](school.md#25-visuals) before sending material. Give each artist
the master and their own context before showing anyone else's ideas. Send this
alone and give them room to work.

> What would you love to see happen to this music?
>
> You have the whole terminal. You can make anything you want with these tools.
> If an idea feels too strange or too ambitious, I’d love to see you try it.
> You decide how far to take it. Speed, pulses, darkness and stillness are all yours.
>
> Start wherever the music takes you. What would you want to watch twice?
> You can direct this piece alone, invite someone in, change the premise or pass.
> Tell me what you want to try and what would help.

If they want help, offer one question at a time. They can skip any of these.

> Which sound makes you want to draw? Want me to find its cue or help get a
> few seconds running in the player?

> What would you try if you didn’t have to keep the first sketch?

> Would you like another artist’s eyes on it? You choose what they see and
> what kind of response you want. You can keep your own cut.

## 5 · Optional two-passage rehearsal

> Pick a moment you care about. Play through the lead-in and the aftermath.
> What do you wish you could see there?

> Jump somewhere distant in the track. Give that passage a life of its own.
> Watch both excerpts together. What would you keep, change or throw away?

One artist can make both. Offer to render them at matching size and playback
speed with the actual music. Keep the passages private. Let the artist decide
whether either study belongs in a take.

### Watch the whole track

> Watch past your favorite moment. What has it made possible by the time
> the music returns? If you love the repetition, let us feel why.

If the artist wants a wider view, offer a moving triptych with `--arc`.
Ask “What can happen in this world at the end that couldn’t happen at the start?”
Let them keep the repetition, change it or choose different moments.

Coordinator, offer [two passages](../docs/visuals.md#rehearse-two-passages)
with the artist’s chosen times or offer a musical return with `--return-pair`.
Try `--flash-check` for early warnings on a sketch. Use `--lanes` and `--probe-lanes` to help with
a missing gesture. Share only the relevant cue or clip.

Restore the original materials and review the whole performance.
Check the longest gap between highlights as well as the cuts. Preserve each
artist’s actual choices in both rounds under section 2.5 of the school brief.

## 6 · Coordinator checks

Compare the chosen study and the player at the same time and size. Replay the
cue, seek back and check the small view. Show any lost detail to its artist.
Offer help with a specific tool or redraw. Review the revision together.

Use [section 2.9](school.md#29-render-verify-then-ask-local-preview-or-pr) for
the commands. A Tidal frame four seconds into a clip starting at twelve
matches second sixteen of the track. Check the installed player too.
Save the pairs, times, sizes, glyph tiers and revisions privately. Flag
unseen work for review. Keep the full audits in octant and half-block views
and the school's remaining delivery checks. A rehearsal gives no permission
to push, publish or start a new trial.


## Leave something for later

> Is there anything you'd like to remember next time? You can keep it just
> for yourself, leave it unfinished or let it go.

The artist can write a private note with `cvm room remember --topic ideas -`,
see it later with `cvm room recall` and remove it with `cvm room forget ID`.
Keep those separate from anything explicitly offered for publication.
