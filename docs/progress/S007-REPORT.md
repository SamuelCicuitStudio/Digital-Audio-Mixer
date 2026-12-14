# S007 · External product review

[Gallery](../architecture/visuals/README.md) · [Product guide](../architecture/PRODUCT-CONCEPT.md) · [Session log](SESSION-LOG.md#s007)

## Changes

- Replaced the six-input face with twelve female combo sockets. All fourteen male outputs have projecting pins and their own rear panel. Two of them are dedicated to Main L/R. The extra listening jack mirrors Main L/R.
- Added a small status screen, shared signal light, service side, rack tray, six-unit stack, both receiver faces, wear studies and an event scene. Meters for individual inputs stay in software.
- Fixed the listening destinations. Only the receiver gets an app-selected source. Its arrows select a frequency range. The mixer jack, phone and PC monitor stay on Main L/R.
- Reconciled physical counts and group labels in the handbook. The active-channel modes and 96 × 96 USB capacity remain proposals. The previous internal drawing is archived unchanged.

## Review limits

The 240 × 145 × 84 mm mixer, open 19-inch tray, 2U target, summary display text, receiver’s 15 mm body and 3 mm closed clip allowance are illustrative. The [fit study](../architecture/PRODUCT-CONCEPT.md#fit-check) uses example shell diameters. The [radio range view](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals/24-range.svg) uses placeholder letters. No component, frequency, circuit or PCB decision follows from these illustrations.

Open issues include release-tab reach with thick boots, side and rear connector clearance, shelf retention, antenna access, receiver clip force, Main jack volume control, screen-free range feedback, regional range options and independent cue count. No hardware fit, mass, battery, timing, coverage or simultaneous routing result is available.

**Next task T02** — Print the [sheets](../architecture/visuals/mockup-a4.pdf), verify the scale, place the faces on a full-size dummy and repeat the centre-plug, corner, rack and wearable checks. Record the limiting dimension and required change for each failed operation.

## Visual checks

Rebuilding produced the same 22 SVG files byte for byte. The review checked SVG references, text bounds, connector genders and counts, module IDs, five expansion cables, channel totals and the six app modes. All eight PNGs opened successfully. Each of the two PDF scale bars measured 50.02 mm in the exported file. Verify the physical print separately.

All 19 Markdown pages are reachable from the root overview. Local links and anchors, subsystem identifiers, the original session history and the unchanged archived illustration passed their checks.

## File inventory

Paths are relative to the repository root. The [previous gallery](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/66e69529dad3189ee2db8dd3c07eeae50fec1ddee43d8fc97c77468338cc2e5a/docs/architecture/visuals) preserves the original files. The product guide links to older studies.

### Created

```
docs/architecture/visuals/03-outputs.png
docs/architecture/visuals/05-side.svg
docs/architecture/visuals/06-connectors.svg
docs/architecture/visuals/07-dimensions.svg
docs/architecture/visuals/08-receiver-hero.png
docs/architecture/visuals/08-receivers.svg
docs/architecture/visuals/09-receiver-views.svg
docs/architecture/visuals/10-receiver-dimensions.svg
docs/architecture/visuals/11-hand.png
docs/architecture/visuals/12-belt.png
docs/architecture/visuals/13-comparison.svg
docs/architecture/visuals/14-family.png
docs/architecture/visuals/15-engineer.png
docs/architecture/visuals/16-stack.svg
docs/architecture/visuals/17-listening.svg
docs/architecture/visuals/18-ecosystem.svg
docs/architecture/visuals/19-allocation.svg
docs/architecture/visuals/20-daisy.svg
docs/architecture/visuals/21-middle.svg
docs/architecture/visuals/22-surface.svg
docs/architecture/visuals/23-installed.png
docs/architecture/visuals/23-rack.svg
docs/architecture/visuals/24-range.svg
docs/architecture/visuals/25-scale.svg
docs/architecture/visuals/mockup-a4.pdf
docs/architecture/visuals/print-panels.svg
docs/architecture/visuals/print-sides.svg
docs/progress/S007-REPORT.md
```

### Modified

```
PROJECT.md
README.md
docs/README.md
docs/REQUIREMENTS.md
docs/ROADMAP.md
docs/architecture/LATENCY-BUDGET.md
docs/architecture/LINKED-MIXERS.md
docs/architecture/PRODUCT-CONCEPT.md
docs/architecture/SYSTEM.md
docs/architecture/visuals/01-hero.png
docs/architecture/visuals/02-front.svg
docs/architecture/visuals/03-rear.svg
docs/architecture/visuals/04-enclosure.svg
docs/architecture/visuals/README.md
docs/architecture/visuals/build.mjs
docs/decisions/README.md
docs/progress/SESSION-LOG.md
docs/progress/STATUS.md
docs/research/POWER.md
docs/research/README.md
docs/validation/TEST-PLAN.md
```

### Archived or replaced

| Previous path in `docs/architecture/visuals/` | Destination |
| --- | --- |
| `05-chain.svg` | [16-stack.svg](../architecture/visuals/16-stack.svg) |
| `06-ecosystem.svg` | [18-ecosystem.svg](../architecture/visuals/18-ecosystem.svg) |
| `07-exploded.svg` | [Unchanged archive copy](../architecture/archive/06-input-exploded.svg) |
| `08-scale.svg` | [25-scale.svg](../architecture/visuals/25-scale.svg) |
