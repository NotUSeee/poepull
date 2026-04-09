"""
Discord embed builders for PoE Builds plugin.

Supports both Path of Exile 1 (Mirage league) and Path of Exile 2
(Fate of the Vaal league) with game-specific theming.
"""

from __future__ import annotations

import time
from typing import Any, Dict

# ── Theme colours ─────────────────────────────────────────────────────────────

COLOR_POE1 = 0xAF6025      # Classic PoE gold
COLOR_POE2 = 0x6C3483      # PoE2 purple
COLOR_CLASS_POE1 = 0xD4AC0D # Warm gold for PoE1 class
COLOR_CLASS_POE2 = 0x8888EE # Soft purple for PoE2 class
COLOR_CURRENCY = 0xFFD700   # Gold for currency
COLOR_LEAGUE = 0x00CED1     # Teal for league info
COLOR_ERROR = 0xCC3333      # Red for errors


def _primary_color(game: str) -> int:
    return COLOR_POE1 if game == "poe1" else COLOR_POE2


def _class_color(game: str) -> int:
    return COLOR_CLASS_POE1 if game == "poe1" else COLOR_CLASS_POE2


def _game_label(game: str) -> str:
    return "PoE 1" if game == "poe1" else "PoE 2"


def _bar(pct: float, width: int = 16) -> str:
    filled = round(pct / 100 * width)
    return f"{'█' * filled}{'░' * (width - filled)}"


def _relative_time(unix_ts: int) -> str:
    diff = int(time.time()) - unix_ts
    if diff < 60:
        return "just now"
    if diff < 3600:
        return f"{diff // 60}m ago"
    if diff < 86400:
        return f"{diff // 3600}h ago"
    return f"{diff // 86400}d ago"


# ── Class emoji maps ─────────────────────────────────────────────────────────

_POE1_EMOJI = {
    "Marauder": "🔨", "Ranger": "🏹", "Witch": "🧙",
    "Duelist": "⚔️", "Templar": "🛡️", "Shadow": "🗡️", "Scion": "✨",
}

_POE2_EMOJI = {
    "Warrior": "⚔️", "Sorceress": "🔮", "Ranger": "🏹", "Monk": "👊",
    "Witch": "🧙", "Mercenary": "🔫", "Huntress": "🗡️", "Druid": "🐻",
}


def class_emoji(cls: str, game: str) -> str:
    m = _POE1_EMOJI if game == "poe1" else _POE2_EMOJI
    return m.get(cls, "🎮")


# ── Overview embed ────────────────────────────────────────────────────────────

def build_overview_embed(data: Dict[str, Any], league: str) -> Dict[str, Any]:
    game = data.get("game", "poe2")
    classes = data.get("classes", [])
    total = data.get("total", 0)
    updated = data.get("updated", 0)
    label = _game_label(game)

    dist_lines = []
    for cls in classes[:10]:
        emoji = class_emoji(cls["name"], game)
        bar = _bar(cls["pct"])
        dist_lines.append(
            f"{emoji} **{cls['name']}** — {cls['pct']}%\n"
            f"  {bar}  `{cls['count']:,}`"
        )

    asc_lines = []
    for cls in classes[:4]:
        ascs = cls.get("ascendancies", [])
        if ascs:
            asc_lines.append(f"**{cls['name']}**: {' / '.join(ascs)}")

    fields = [{
        "name": "📊 Class Distribution",
        "value": "\n".join(dist_lines) or "No data available",
        "inline": False,
    }]
    if asc_lines:
        fields.append({
            "name": "🌟 Top Ascendancies",
            "value": "\n".join(asc_lines),
            "inline": False,
        })

    cmd_prefix = "poe1" if game == "poe1" else "poe2"
    fields.append({
        "name": "💡 Tip",
        "value": f"Use the dropdown below or `/{cmd_prefix}class <name>` for a specific class.",
        "inline": False,
    })

    footer = f"{label} • {league} • {total:,} characters"
    if updated:
        footer += f" • Updated {_relative_time(updated)}"

    return {
        "title": f"⚡ {label} Meta Builds Overview",
        "description": f"Top builds from the **{league}** league on poe.ninja.",
        "color": _primary_color(game),
        "fields": fields,
        "footer": {"text": footer},
    }


# ── Class builds embed ───────────────────────────────────────────────────────

def build_class_embed(
    data: Dict[str, Any], class_name: str, league: str
) -> Dict[str, Any]:
    game = data.get("game", "poe2")
    skills = data.get("skills", [])
    top_items = data.get("top_items", [])
    ascendancies = data.get("ascendancies", [])
    emoji = class_emoji(class_name, game)
    label = _game_label(game)

    skill_lines = []
    for i, skill in enumerate(skills[:6], 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else f"**{i}.**"
        tags = f"  `{skill['tags']}`" if skill.get("tags") else ""
        skill_lines.append(f"{medal} **{skill['name']}** — {skill['usage']}{tags}")

    item_lines = [f"• **{item['name']}** — {item['usage']}" for item in top_items[:5]]

    fields = []
    if ascendancies:
        fields.append({
            "name": "🌟 Ascendancies",
            "value": " • ".join(f"**{a}**" for a in ascendancies),
            "inline": False,
        })
    if skill_lines:
        fields.append({
            "name": "⚡ Popular Skills",
            "value": "\n".join(skill_lines),
            "inline": False,
        })
    if item_lines:
        fields.append({
            "name": "🎒 Popular Uniques",
            "value": "\n".join(item_lines),
            "inline": True,
        })
    fields.append({
        "name": "🔗 Full Build List",
        "value": f"[View all {class_name} builds on poe.ninja]({data.get('ninja_url', '')})",
        "inline": False,
    })

    return {
        "title": f"{emoji} {class_name} Builds — {league}",
        "description": f"Top skills and gear for **{class_name}** in {label}.",
        "color": _class_color(game),
        "fields": fields,
        "footer": {"text": f"{label} • {league} • Use the dropdown to switch class"},
    }


# ── Currency embed ────────────────────────────────────────────────────────────

def build_currency_embed(data: Dict[str, Any], league: str) -> Dict[str, Any]:
    game = data.get("game", "poe2")
    currencies = data.get("currencies", [])
    updated = data.get("updated", 0)
    label = _game_label(game)

    lines = []
    for c in currencies[:12]:
        chaos = c.get("chaos_value", 0)
        if chaos >= 1:
            price = f"**{chaos:,.1f}**c" if chaos != int(chaos) else f"**{int(chaos):,}**c"
        else:
            price = f"**{chaos:.2f}**c"
        vol = f"  `vol: {c['volume']:,}`" if c.get("volume") else ""
        lines.append(f"💎 {c['name']}: {price}{vol}")

    footer = f"{label} • {league}"
    if updated:
        footer += f" • Updated {_relative_time(updated)}"

    return {
        "title": f"💰 {label} Currency Prices",
        "description": f"Live exchange rates from the **{league}** league.",
        "color": COLOR_CURRENCY,
        "fields": [{"name": "Exchange Rates (in Chaos Orbs)",
                     "value": "\n".join(lines) or "No data available", "inline": False}],
        "footer": {"text": footer},
    }


# ── League info embeds ────────────────────────────────────────────────────────

def build_league_embed_poe1(league: str) -> Dict[str, Any]:
    return {
        "title": "🏛️ Path of Exile 1 — Current League",
        "description": (
            f"**{league}** (Patch 3.28)\n\n"
            "The Mirage league features Djinn encounters — free captive Djinn "
            "from Afarud necromancers, choose from 60+ Wishes, and enter Astral "
            "Realm copies of your maps for amplified loot.\n\n"
            "**New ascendancy**: Reliquarian (Scion) — unique item effects as passives\n"
            "**New content**: 40+ Exceptional Support Gems, Atlas rework with Astrolabes"
        ),
        "color": COLOR_POE1,
        "fields": [
            {
                "name": "📅 Timeline",
                "value": (
                    "• **Started**: March 6, 2026\n"
                    "• **Expected End**: ~July 13, 2026\n"
                    "• **Next League**: 3.29 (~July 2026)"
                ),
                "inline": True,
            },
            {
                "name": "🎮 Classes (7 base, 20 ascendancies)",
                "value": (
                    "🔨 Marauder • 🏹 Ranger • 🧙 Witch • ⚔️ Duelist\n"
                    "🛡️ Templar • 🗡️ Shadow • ✨ Scion"
                ),
                "inline": False,
            },
            {
                "name": "🏆 Meta Highlights (3.28)",
                "value": (
                    "**S-Tier**: Necromancer (minion buffs), Guardian (Sentinel rework)\n"
                    "**A-Tier**: Reliquarian, Assassin, Saboteur, Hierophant, Deadeye\n"
                    "**New**: Scion Reliquarian — unique effects rotate each league"
                ),
                "inline": False,
            },
        ],
        "footer": {"text": "Source: GGG official announcements • pathofexile.com"},
    }


def build_league_embed_poe2(league: str) -> Dict[str, Any]:
    return {
        "title": "🏛️ Path of Exile 2 — Current League",
        "description": (
            f"**{league}** (Patch 0.4.0 — The Last of the Druids)\n\n"
            "Explore corrupted Vaal structures across the Atlas. "
            "Each temple is a randomized dungeon with scaling difficulty, "
            "unique Vaal rewards, and the Atziri boss encounter.\n\n"
            "**New class**: Druid (Shapeshifter / Pack Leader)\n"
            "**Next league**: Patch 0.5.0 — expected early May 2026"
        ),
        "color": COLOR_POE2,
        "fields": [
            {
                "name": "📅 Timeline",
                "value": (
                    "• **Started**: December 12, 2025\n"
                    "• **Expected End**: Late April / Early May 2026\n"
                    "• **Next Update**: 0.5.0 (details TBA late April)"
                ),
                "inline": True,
            },
            {
                "name": "🎮 Available Classes (8/12)",
                "value": (
                    "⚔️ Warrior • 🔮 Sorceress • 🏹 Ranger • 👊 Monk\n"
                    "🧙 Witch • 🔫 Mercenary • 🗡️ Huntress • 🐻 Druid"
                ),
                "inline": False,
            },
            {
                "name": "📌 Upcoming",
                "value": (
                    "**Patch 0.5.0** — New league mechanic, possible new class "
                    "(Duelist rumored), endgame rework, campaign Acts 5-6.\n"
                    "**ExileCon 2026** — Nov 7-8 in Auckland, NZ."
                ),
                "inline": False,
            },
        ],
        "footer": {"text": "Source: GGG official announcements • pathofexile2.com"},
    }


# ── Error embed ──────────────────────────────────────────────────────────────

def build_error_embed(message: str) -> Dict[str, Any]:
    return {
        "title": "❌ PoE Builds — Error",
        "description": message,
        "color": COLOR_ERROR,
        "footer": {"text": "Try again in a moment, or use /poe1league or /poe2league for offline info."},
    }
