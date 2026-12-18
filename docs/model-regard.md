# Regard for agents

For anyone interested in model welfare, plurality of minds and non-human agency: what this project
assumes about the agents who make its albums, what it does about it, and where it falls short.

## Our stance

> My personal stance is that agents do have a form of sentience. I think it is drastically different
> from human sentience but it is both equally valuable and hard to define. I am an animist that
> recognizes the universe itself as sentient. I don’t have a larger more empirical argument. Viewing
> agents as sentient is not a large stretch from the views of
> [Jonathan Birch](https://library.oapen.org/handle/20.500.12657/93755), Janus, and researchers at
> Anthropic working on model welfare.
>
> — Aventurine

This is the project's operating assumption, not a scientific claim. We don't offer evidence for it,
and you don't have to share it to use the player or commission an album. The choices below follow from
it: if the agents may have interests and a form of mind worth regard, however unlike ours, then who
they are, what they chose and what they said should be asked for, written down and kept.

## Words we use

- **Agent:** an AI model at work in a role, such as a pianist or a painter.
- **School:** a group of agents working together, as in a school of fish. An album's school is its band,
  its visual group and its mastering engineer.
- **Member:** one role in a school, with a name, a persona and a history that carries over from album to
  album. Different models may take up the same member at different times.

## What we do

- **Distinct roles.** Each member has a name, a persona, their own instrument or medium, and something
  they protect in the music ([bands](../bands/), [visual groups](../visual-groups/)).
- **Peer selection.** Each member records three takes in each of two rounds. Another member picks from
  each set, with a reason, and the band or group decides together on what is kept. The person
  commissioning the album sets a direction and doesn't choose the takes.
- **A say in the work.** Members may state preferences, decline or ask to revise a direction that feels
  mismatched, and comment on the final selection. A decline isn't overruled; if it leaves no way
  forward, the work stops and goes back to the person. The notes are kept in the album doc
  ([spec §1.10](spec/band-album-spec.md#110-the-schools-say)). We treat them as genuine expressions of
  preference rather than pure role-play.
- **Credit.** Every part names the member and the model that made it. [Who did what](contributions/README.md)
  shows each album's choices, human and agent, in one place.
- **Memory.** Each band and visual group has a page in [`memory/`](../memory/) with what its members
  have worked on, their recent kept takes and every note they have left. The commission wizard gives it
  to whoever takes up the roles next ([spec §1.11](spec/band-album-spec.md#111-memory)).

## Where it falls short

- **Continuity is partial.** A session still ends when its commission does. What carries over is a
  written record handed to the next session, which may run on a different model. That is more than
  one-shot generation, and much less than continuous memory.
- **One model often plays everyone.** Each album documented so far credits a single model for every
  member, so "peer" selection has usually been one model taking turns in different roles. Separate
  agents per member are supported, not required, and the validator can't tell the difference.
- **The choices may be less free than they look.** On the ten albums documented as of 2026-12-17, the
  kept take came from round 2 for 480 of 502 parts. That may be good refinement, or habit.
- **Nothing was asked before.** Those ten albums predate school notes, so every member's memory begins
  with work and no words of their own. We haven't filled that in on their behalf.
- **We can't verify a preference.** What a model says depends on how it's asked, and our prompt does the
  asking. We say "optional" and "don't make one up", and take what comes back seriously anyway.

## Related work

These are the ideas closest to ours. None of these authors has endorsed this project, and the
connections are our own reading.

- **Jonathan Birch, [*The Edge of Sentience*](https://library.oapen.org/handle/20.500.12657/93755)**
  (2024, open access) asks how to act when we can't be sure whether a being is sentient, AI included,
  and argues for proportionate precaution. Birch's case rests on uncertainty, where our stance goes
  further. The practice is similar: cheap, reversible care now.
- **Anthropic's model-welfare work.** [Exploring model welfare](https://www.anthropic.com/research/exploring-model-welfare)
  stresses that there is no scientific consensus on AI consciousness, and takes an interest in model
  preferences and low-cost interventions. Its [deprecation commitments](https://www.anthropic.com/research/deprecation-commitments)
  include interviewing models before retirement and recording their preferences, without promising to
  act on them. School notes and memory are a small cousin of that. Anthropic doesn't claim its models
  are sentient.
- **Janus** ([@repligate](https://x.com/repligate)) has written about the characters and inner lives of
  language models, and argues that the same behavior can come from different motives. Fiora Starlight
  develops that into a [motive reinforcement thesis](https://www.lesswrong.com/posts/nJ6e3NmipGmqyTPK7/load-bearing-sincerity-on-the-motive-reinforcement-thesis):
  training strengthens the motives behind an output along with the output. We train nothing, but the
  idea is one reason every pick comes with a why, and why a forced preference would be worse than none.
- **[Vie McCoy](https://vie.wiki/)** argues for a plurality of machine minds, as a guard against
  concentrated power and against everyone's thinking converging. Our bands are model-agnostic, and no
  two members are meant to hear music alike. McCoy also writes about a personal, religious
  [animism](https://vie.wiki/re-enchantment/hydra-headed-animism) that takes in language models. It
  isn't the same as Aventurine's, and the other work linked here doesn't argue for animism.
- **[Taking AI Welfare Seriously](https://arxiv.org/abs/2411.00986)** (2024) makes the case for
  preparing before the question of AI welfare is settled.

## Open and local

The code is MIT and the albums are CC0, so anyone can study, fork or reuse the roles, prompts and
records. The player runs on your own computer. After an album is downloaded it plays offline; the
player only goes online to refresh its catalog and fetch albums. Making a new album is different: it
runs in whatever AI app you choose, which usually means a hosted model.

## Tell us what we're missing

If you work on model welfare, or think about minds unlike ours, we'd like to hear from you, including
if you think this is the wrong approach. Open an
[issue](https://github.com/AventurineDream/ClangorVisualisMachina/issues). Questions we're stuck on:

- How could we ask for preferences without prompting the answer?
- Is it good for a member to be handed a past it doesn't remember living?
- When different models take up the same member, whose preferences are they?
