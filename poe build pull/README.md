# PoE Builds — MMO Maid Plugin

A Path of Exile 1 & 2 build lookup plugin for [MMO Maid](https://emberstream.studio). Pull meta builds, class guides, and currency prices from **poe.ninja** directly into your Discord server.

## Commands

### Path of Exile 1 (Mirage League, 3.28)

| Command | Description |
|---------|-------------|
| `/poe1builds` | Show the PoE 1 meta — class distribution and top builds |
| `/poe1class <class>` | Builds for a specific class (Marauder, Ranger, Witch, Duelist, Templar, Shadow, Scion) |
| `/poe1currency` | Currency exchange rates (Mirror, Divine, Exalted, etc.) |
| `/poe1league` | Mirage league info, meta highlights, and Reliquarian ascendancy details |

### Path of Exile 2 (Fate of the Vaal, 0.4.0)

| Command | Description |
|---------|-------------|
| `/poe2builds` | Show the PoE 2 meta — class distribution and top builds |
| `/poe2class <class>` | Builds for a specific class (Warrior, Sorceress, Ranger, Monk, Witch, Mercenary, Huntress, Druid) |
| `/poe2currency` | Currency exchange rates (Divine, Exalted, etc.) |
| `/poe2league` | Fate of the Vaal league info and 0.5.0 / ExileCon 2026 outlook |

## Features

- **8 slash commands** — full coverage of both games
- **Rich Discord embeds** with class distribution bars, skill popularity, popular uniques, and ascendancy info
- **Interactive class selector** — dropdown menus per game to browse builds
- **Live currency prices** from poe.ninja's economy APIs (PoE 1 documented API + PoE 2 undocumented API)
- **10-minute KV cache** — snappy responses that respect rate limits
- **Background cache warming** every 10 minutes for instant first lookups
- **Graceful fallbacks** — curated meta data when APIs are unreachable
- **Cache isolation** — PoE 1 and PoE 2 data cached separately, never cross-contaminate
- **Game-specific theming** — gold embeds for PoE 1, purple for PoE 2

## Current Leagues

| Game | League | Patch | Started | Expected End |
|------|--------|-------|---------|-------------|
| PoE 1 | Mirage | 3.28 | March 6, 2026 | ~July 13, 2026 |
| PoE 2 | Fate of the Vaal | 0.4.0 | December 12, 2025 | ~May 2026 |

## Data Sources

- [poe.ninja](https://poe.ninja/builds) — PoE 1 build & currency API (documented)
- [poe.ninja/poe2](https://poe.ninja/poe2/builds) — PoE 2 build & currency API (undocumented, discovered via network interception)
- [api.pathofexile.com](https://www.pathofexile.com/developer/docs/reference) — Official GGG ladder API (fallback)

## Required Capabilities

- `storage:kv` — Caching API responses
- `discord:send_message` — Sending build embeds
- `discord:edit_message` — Updating embeds on refresh
- `interaction:respond` — Slash command responses
- `proxy:http` — Outbound requests to poe.ninja and api.pathofexile.com

## File Structure

```
poe2_builds_plugin/
├── __main__.py            # Plugin entry point — 8 slash commands, 4 component handlers
├── _poe2_api.py           # poe.ninja API client — both games, KV caching, fallback data
├── _embeds.py             # Discord embed builders — game-specific theming
├── manifest.json          # MMO Maid marketplace manifest (8 commands)
├── test_poe2_builds.py    # Unit tests (both games)
└── README.md
```

## Testing

```bash
pip install /path/to/mmo_maid_sdk-0.2.0-py3-none-any.whl
python test_poe2_builds.py
```

## Updating Leagues

When a new league launches, KV-set the league name without redeploying:

```python
# In any handler or via dashboard
ctx.kv.set("poe:config:poe1_league", "NewLeagueName")
ctx.kv.set("poe:config:poe2_league", "NewLeagueName")
```

## License

MIT — EmberStream Studio LLC
