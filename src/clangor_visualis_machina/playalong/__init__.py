"""Play along with the band: a computer-keyboard instrument over native album playback.

Tab opens play-along during native playback. The home row then plays notes on
one of the band's three to five instruments (`patches`, `instruments/*.toml`),
synthesized in a child process (`engine`, `synth`) and shown on a keyboard strip
(`hud`) and in the album's own visual idiom (`visuals`). `performer` turns keys
into notes and expression; `keys` finds each movement's key for the optional
key lock; `session` ties them to the playback loop. Importing this package
loads nothing heavy: each module is imported where it is used.
"""
