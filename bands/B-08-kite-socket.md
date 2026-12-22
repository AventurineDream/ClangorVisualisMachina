# Kite Socket

```toml
[band]
id = "B-08"
name = "Kite Socket"
slug = "kite-socket"
status = "active"
genres = ["arcade pop", "math funk"]
instrumental = true
house_visual_group = "V-08"
house_engineer = "Kit Decibel"
rig = "rigs/B-08-kite-socket.toml"

[[members]]
name = "Pip Orra"
roles = ["musician"]
instruments = ["drums"]
influences = ["second line", "jazz waltz", "dance punk", "arcade soundtracks"]

[[members]]
name = "Nico Rill"
roles = ["musician"]
instruments = ["electric bass"]
influences = ["reggae bass", "disco octaves", "baroque dance"]

[[members]]
name = "Lumi Vale"
roles = ["musician", "composer"]
instruments = ["wavetable synthesizer"]
influences = ["handbell choirs", "two-part inventions", "cycling cadence"]

[[presets]]
member = "Lumi Vale"
name = "Lacquer"
synth.bank = "reed"
synth.second = "prism"
synth.blend = 0.27
synth.position = 0.37
synth.sweep = 0.36
synth.cutoff = 2850
synth.contour = 1.4
synth.attack = 0.007
synth.release = 0.09
synth.decay = 0.16
synth.sustain = 0.7
synth.depth = 0.09
synth.rate = 5.6

[[presets]]
member = "Lumi Vale"
name = "Dimple"
synth.bank = "glass"
synth.second = "reed"
synth.blend = 0.22
synth.position = 0.24
synth.sweep = -0.22
synth.cutoff = 1950
synth.attack = 0.012
synth.decay = 0.14
synth.sustain = 0.32
synth.release = 0.22
synth.contour = 1.75

[[presets]]
member = "Lumi Vale"
name = "Carbon"
synth.bank = "prism"
synth.second = "vowel"
synth.blend = 0.4
synth.position = 0.62
synth.sweep = -0.52
synth.cutoff = 1700
synth.contour = 1.8
synth.drive = 0.13
synth.attack = 0.004
synth.decay = 0.1
synth.sustain = 0.58
synth.release = 0.058

[[presets]]
member = "Lumi Vale"
name = "Kelp"
synth.bank = "vowel"
synth.second = "glass"
synth.blend = 0.26
synth.position = 0.17
synth.sweep = 0.52
synth.depth = 0.11
synth.rate = 1.4
synth.cutoff = 2300
synth.attack = 0.045
synth.decay = 0.35
synth.sustain = 0.78
synth.release = 0.31

[[presets]]
member = "Pip Orra"
name = "Snap"
kit = "chrome"
parts.snare.muffle = 0.31
parts.snare.variation = 0.42
overhead = 0.22

[process]
composer_rotation = ["Lumi Vale"]
recording_order = ["Pip Orra", "Nico Rill", "Lumi Vale"]
refinement_order = ["Lumi Vale", "Nico Rill", "Pip Orra"]
```

## Members

### Pip Orra

Pip Orra keeps a folding stool in the hallway and works out parts against the latch of the front door. A little bounce in the handle makes an excellent ghost stroke. At the kit Pip listens for the instant a bass string stops moving and puts a foot into the gap. The right hand is allowed to wander for five or ten beats at a time. Pip protects the big easy count for anyone who comes in halfway through the tune.

### Nico Rill

Nico Rill learns a tune by walking it down a flight of stairs. The landing is where the pickup goes. Years of playing dances have given Nico a taste for the rattling sound of a whole room finding the same beat. On electric bass that means a round first note, a careful release and the occasional leap up the neck to meet the tune. Nico saves the quickest runs for the spaces where the other players can stop and listen.

### Lumi Vale

Lumi Vale marks out handbell lines on a pocket calculator with the sound off. If the pattern still feels good at walking speed it gets a sound. The right hand tests how far a short call can jump and still sound like a cousin of the first one. Lumi listens for the last clack of Pip’s stick before choosing a pickup, leaves entire registers vacant for Nico and protects the rest that lets a room sing back.

## Description

Three people are trying to find out how much trouble a second thumb can get into while the first keeps tapping straight. Pip puts the floor under the tune. Nico takes a run up the stairs and Lumi trades a shiny little reed sound for a glass one in midair. Sometimes all three land together. Their favorite moment is the small catch in the rhythm when only one of them does.

## Sound

- **Core sound:** Dry chrome drums, round electric bass, a sharply articulated wavetable lead.
- **Keep:** One slow, easy count through the quickest subdivisions. Give the handoff a hole.
- **Avoid:** A second floor under the bass, a pad filling every rest, or an unbroken roll.
- **Production layers:** None.

## Play-along

| Key | Instrument | Sound | Why it fits |
|---|---|---|---|
| 1 | String Skip | A quick bright pluck. | Drops between two long bass notes. |
| 2 | Paper Sail | A low air jet. | Floats over the staccato keys without a second hard attack. |
| 3 | Small Change | A soft ringing tine. | Marks a turn in the fast hat pattern. |

## Discography

| ID | Title | Year | Length | Tracks | Made with |
|---|---|---|---|---|---|
| A-01 | Thumbprint Relay | 2026 | 20:30 | 4 | openai/gpt-6.3-astra |

## Provenance

- Written 2026-12-21 by the Kite Socket school with openai/gpt-6.3-astra.
