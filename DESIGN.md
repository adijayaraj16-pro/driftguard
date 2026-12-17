# DriftGuard design system

DriftGuard is a strategy-risk workspace for Delta Demo. Use the supplied Delta Exchange reference for its dark tonal surfaces, compact spacing, warm orange accents, and Aileron typography. The dashboard uses DriftGuard branding, a compact status header, and a workspace organized around market data, strategy health, and decision evidence.

## Color

| Token | Value | Use |
| --- | --- | --- |
| Canvas | `#17191F` | App background |
| Surface | `#242831` | Sidebar, cards, inputs and tables |
| Border | `#3B4350` | Card and table dividers |
| Text | `#F1F3F5` | Headings, labels and values |
| Muted | `#AEB6C2` | Units, provenance and supporting text |
| Accent | `#FF812F` | Primary actions and the active navigation marker |
| On accent | `#181310` | Labels on filled orange actions |
| Healthy | `#61DBAB` | Healthy state and confirmed recovery |
| Watch | `#FFCC70` | Watch state and simulated data |
| Critical | `#FF8796` | Critical state and failures |
| Cached | `#9AC2FF` | Cached data and its timestamp |

Use orange for actions and a teal or gray comparison series beside the orange series. Pair every risk and provenance color with a readable label.

## Typography and spacing

- Use Aileron Regular (400) for body text, Semibold (600) for labels and controls, and Bold (700) for headings. Keep the font files local to the app. Streamlit’s sans-serif and system fallbacks cover loading failures and glyphs outside the bundled Latin subset.
- Use 16 px body text and 14 px supporting data. Scale the page title from 28 px to 40 px. Use tabular numerals for prices, exposure, and P&L.
- Build spacing on 4, 8, 16, 24 and 32 px increments. Use 8 px corners for inputs and buttons, 12 px for panels, and pill shapes for concise status labels.

## Dashboard layout

- Start with a DriftGuard header, a Delta Demo context label, and the latest sampled BTCUSD close with its source label. Keep setup controls in the sidebar. Put the live journey, market, strategy health, fill check, and allocation at the front of the tab bar.
- On wider screens, use side-by-side panels for complementary evidence such as the replay chart and next-trade allocation. Give the chart the larger column.
- Below 640 px, stack the header and keep the price source visible. Let tabs and wide tables scroll within their own region. Place market metrics above the chart and size the chart to its container.
- Place the status, next allocation and reason before optional visual effects. Chart legends, currencies, time ranges and data provenance stay visible. When data is absent, show its state beside the affected result.
- Use text and borders for keyboard focus. Keep the effects toggle reachable and support reduced motion.

## Implementation

- The root and dashboard `.streamlit/config.toml` files share the color and typography configuration so both launch locations render the same theme.
- Dashboard CSS styles the DriftGuard header, focus, health panel, and status badges. Keep new component styling scoped to project classes or stable Streamlit test IDs.
- Store the local font files and their distributor’s license under `dashboard/static/fonts/`.

[Delta Exchange visual reference](https://www.delta.exchange/) · [Aileron font distribution](https://fontsource.org/fonts/aileron/about) · [Streamlit theming](https://docs.streamlit.io/develop/concepts/configuration/theming)
