# Corporate design system style memory

Source archive: (prior deal chart package)

## Extracted primitives

- Fonts present in archive:
  - `Inter-Regular.otf`
  - `Inter-Medium.otf`
  - `Inter-Demi.otf`
- Core chart palette from `SKILL.md` and chart generators:
  - `BLU #236CFF`
  - `ACT #6B6C72`
  - `DK #333333`
  - `GRY #D9D9D9`
  - `NOTE #999999`
  - `ORG #FF8000`
  - `RED #E63946`
- Deck structure cues from `deck_structure_v7.md`:
  - white-first surfaces
  - narrative panel paired with evidence
  - disciplined type scale
  - minimal color roles with blue as the primary accent
  - gray note/source styling instead of decorative chrome

## Port decisions for the workflow demo

- Use `#236CFF` as the single dominant accent.
- Use corporate design system neutrals for body copy, borders, and muted states:
  - text `#333333`
  - muted text `#6B6C72`
  - notes `#999999`
  - borders `#D9D9D9`
- Keep warning/error states aligned to corporate design system chart accents:
  - warning `#FF8000`
  - critical `#E63946`
- Preserve the paired structure of narrative + evidence on each phase screen rather than using a purely decorative animation shell.
- Extracted corporate design system fonts are stored in `src/assets/fonts/` for future app wiring or export.
- Real corporate design system chart images were removed from the demo package. The current charts are synthetic SVG components that preserve the visual language without retaining sensitive deal data.

## Known constraint

- The workflow component imports the corporate design system font files directly. That works in modern React bundlers that support asset imports. If this is moved into a different environment, the font-loading step may need to be adapted to that build system.
