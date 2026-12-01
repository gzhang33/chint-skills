# CHINT 2026 Visual System and Typography

Use this file as rationale and role guidance. Keep all executable brand colors and the font family in `spec/brand_tokens.json`; do not duplicate their values here.

## Theme roles

| Token | Use |
|---|---|
| `theme.blue` | Main brand emphasis, core data, and actions |
| `theme.primary_dark` | Deep blue banner gradient endpoint and dark accent |
| `theme.cyan` | Secondary accents, table header emphasis, flow markers, and highlights |
| `theme.navy` | Body-slide, contents, and document titles |
| `theme.bright_blue` | Secondary multi-series chart accent |
| `theme.ice` | Text on dark brand backgrounds |
| `theme.white` | Text or surfaces on dark backgrounds |
| `theme.background` | Neutral light canvas background |
| `theme.text_dark` | Primary dark body copy |
| `theme.text_soft` | Secondary body copy |
| `theme.muted` | Supporting text, captions, and footer details |
| `theme.light_bg` | Subtle card, callout, and table zebra surfaces |
| `theme.card_border` | Neutral card and table borders |
| `theme.green` | Growth, pass, and green-energy secondary accent |
| `theme.grass_green` | Additional green series accent |
| `theme.teal` | Smart low-carbon secondary accent |
| `theme.warning` | Pending confirmation and caution status |
| `theme.alert` | Critical issue and alert emphasis |
| `theme.font` | 正泰拓新体 / CHINTinno editable CJK text |
| `theme.font_latin` | CHINTinno Latin and cross-platform CSS/Word font name |

Use the existing brand color hierarchy consistently. Change token values only in the JSON source after the brand owner approves the change.

## Editable text and charts

Use 正泰拓新体 for editable slide text, including the Latin, East Asian, and complex-script font records. The receiver must have the bundled CHINTinno font installed. Font embedding is off by default.

Use native PowerPoint charts for supported data comparisons and trends. Use native shapes for processes, matrices, and other diagrams that users should edit. Use a raster graphic for complex visualizations only when a native editable version is not reasonably available; retain the chart data as inspectable source information.

## Layout hierarchy

- **Cover:** one product or presentation title, an optional source-backed subtitle, and the template's `标题幻灯片` layout artwork (native shapes and pictures, not a pasted bitmap).
- **Chapter divider:** one section title; the `节标题` layout supplies the KV band, gradient overlay and accent line as native shapes. No further rule is drawn below the band.
- **Body:** one clear headline, supporting evidence, and an editable visual that matches the content.
- **Closing:** the template's `末尾幻灯片` layout already carries the KV, THANKS, the group mark and the copyright line. Add nothing on top of it.

Keep regular body copy left aligned, use clear hierarchy, and preserve enough margin for long Chinese or English labels. Judge text fit from PowerPoint and WPS output with the required font installed.

## Multi-series palette

`chart_palette` in `spec/brand_tokens.json` defines the ordered series palette (seeded from `theme.blue` and `theme.cyan`, followed by secondary green, teal, bright blue, grass green, amber warning, and alert red). Semantic warning and status colors carry independent meanings, not replacement brand tokens. Do not infer a value's positive or negative meaning from its label color.
