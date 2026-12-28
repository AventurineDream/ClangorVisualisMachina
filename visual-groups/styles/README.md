# Visual group style bases

Each TOML defines a material field, six named palette roles and independent
motion defaults. `StyleScene` uses those choices to paint a fractal background,
a middle orbit layer and foreground groups that react to individual score parts.
Import the style and extend the painter for a composed scene, or preview the
base against an existing album:

```sh
uv run python -m clangor_visualis_machina.viz.preview 1 1 --style visual-groups/styles/V-01.toml
uv run python -m clangor_visualis_machina.viz.preview 1 all --audit --style visual-groups/styles/V-01.toml
```

The audit measures the displayed colors and geometry, plus the FlashMeter
heuristic at 24 frames per second. Use `--safety` for a separate 30 fps scan. The hue spread is a normalized effective
hue-bin count. Spatial coverage is the fraction of sampled pixels whose OKLab
lightness deviates by at least 0.06 from the 20th percentile. Motion is the
mean absolute lightness change at 4 samples per second. Cross-track distances
compare time-averaged OKLab grids. Use `--motion reduced`, `--motion still` and
`--color none` to audit those display modes.
