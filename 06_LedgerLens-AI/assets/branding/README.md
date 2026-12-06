# LedgerLens AI — branding assets (source of truth)

`assets/branding/` is the **single source of truth** for LedgerLens AI brand assets (owner decision, 06 December 2026). A future frontend (none exists; the MVP is CLI-first, ADR-08) copies them into its own static folder at build time; it does not keep a second master.

## Brand identity

| Item | Value |
|---|---|
| Product | LedgerLens AI |
| Descriptor | Autonomous Financial Intelligence & Audit Platform |
| Company | By Saffronyx.in |
| Company tagline | Designing Intelligent Systems That Last. |

The descriptor and the tagline are separate: never merge them into one line.

## Files

| File | Use |
|---|---|
| `ledgerlens-logo.png` | **Primary** horizontal logo. The supplied original, unmodified, transparent background, 2172 × 724. Use on light backgrounds. |
| `ledgerlens-logo-light.png` | The original flattened on white (no transparency), for light surfaces and tools without alpha. |
| `ledgerlens-logo-dark.png` | For dark backgrounds: dark-navy parts recoloured to white, blue and teal kept, on navy `#0B1F3A`. Derived from the original. |
| `ledgerlens-icon.png` | Symbol only (document, magnifier and check, swoosh), 512 × 512, transparent. Cropped from the original. |
| `favicon.png` | Symbol on white, 64 × 64. |

Only the primary logo is the source. The other four are derived from it with Pillow; no logo artwork was redrawn.

## Palette

| Name | Hex |
|---|---|
| Navy | `#0B1F3A` |
| Deep Blue | `#123B63` |
| Teal | `#00A88F` |
| White | `#FFFFFF` |

## Usage rules

- Do not stretch, recolour, crop or redraw the logo. Keep clear space around it of at least the height of the document symbol's top bar.
- Dark surfaces use the `-dark` file; light surfaces use the primary or the `-light` file.
- Use the icon where the full logo does not fit (app bar, avatar).

## Known limits

- The source is a raster image. There is no SVG; a vector master has not been supplied.
- The dark variant is produced by recolouring; the symbol outline shows slight mottling at full size.
- `favicon.png` is a single 64 × 64 PNG. No `.ico` or multi-size set exists.
- No `apple-touch-icon`, `og:image` or other size set has been generated.
