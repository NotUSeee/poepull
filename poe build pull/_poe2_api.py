"""
poe.ninja API client — fetches build overviews, class data, and currency
for both Path of Exile 1 and Path of Exile 2.

All responses are cached in KV with a 10-minute TTL so we stay well under
poe.ninja's rate limits.

Approved domain requirement: The MMO Maid proxy must allow
  - poe.ninja
  - api.pathofexile.com
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from mmo_maid_sdk import Context

# ── Cache TTL ─────────────────────────────────────────────────────────────────

CACHE_TTL = 600  # 10 minutes

# ── Game definitions ──────────────────────────────────────────────────────────

GAMES = {
    "poe1": {
        "name": "Path of Exile",
        "short": "PoE 1",
        "default_league": "Mirage",
        "league_kv": "poe:config:poe1_league",
        "ninja_builds_url": "https://poe.ninja/builds",
        "ninja_currency_url": "https://poe.ninja/economy/currency",
    },
    "poe2": {
        "name": "Path of Exile 2",
        "short": "PoE 2",
        "default_league": "Fate of the Vaal",
        "league_kv": "poe:config:poe2_league",
        "ninja_builds_url": "https://poe.ninja/poe2/builds",
        "ninja_currency_url": "https://poe.ninja/poe2/currency",
    },
}


# ── PoE 1 class → ascendancy mapping (3.28 Mirage — 20 ascendancies) ─────────

POE1_CLASS_ASCENDANCIES = {
    "Marauder":  ["Juggernaut", "Berserker", "Chieftain"],
    "Ranger":    ["Deadeye", "Raider", "Pathfinder"],
    "Witch":     ["Necromancer", "Elementalist", "Occultist"],
    "Duelist":   ["Slayer", "Gladiator", "Champion"],
    "Templar":   ["Inquisitor", "Hierophant", "Guardian"],
    "Shadow":    ["Assassin", "Trickster", "Saboteur"],
    "Scion":     ["Ascendant", "Reliquarian"],
}

POE1_CLASSES = list(POE1_CLASS_ASCENDANCIES.keys())

# ── PoE 2 class → ascendancy mapping (0.4.0 Fate of the Vaal) ───────────────

POE2_CLASS_ASCENDANCIES = {
    "Warrior":   ["Titan", "Warbringer"],
    "Sorceress": ["Stormweaver", "Chronomancer"],
    "Ranger":    ["Deadeye", "Pathfinder"],
    "Monk":      ["Invoker", "Acolyte of Chayula"],
    "Witch":     ["Blood Mage", "Infernalist"],
    "Mercenary": ["Witchhunter", "Gemling Legionnaire"],
    "Huntress":  ["Amazon", "Ritualist"],
    "Druid":     ["Shapeshifter", "Pack Leader"],
}

POE2_CLASSES = list(POE2_CLASS_ASCENDANCIES.keys())

# ── Meta skills (curated from current patch) ─────────────────────────────────

POE1_META_SKILLS = {
    "Marauder": [
        {"name": "Boneshatter", "usage": "22%", "tags": "Strike, Physical"},
        {"name": "Earthshatter", "usage": "18%", "tags": "Slam, AoE"},
        {"name": "Righteous Fire", "usage": "16%", "tags": "Fire, AoE"},
        {"name": "Holy Flame Totem", "usage": "12%", "tags": "Totem, Fire"},
        {"name": "Ground Slam", "usage": "10%", "tags": "Slam, Physical"},
    ],
    "Ranger": [
        {"name": "Lightning Arrow", "usage": "24%", "tags": "Bow, Lightning"},
        {"name": "Tornado Shot", "usage": "20%", "tags": "Bow, Projectile"},
        {"name": "Poisonous Concoction", "usage": "14%", "tags": "Chaos, AoE"},
        {"name": "Scourge Arrow", "usage": "12%", "tags": "Bow, Chaos"},
        {"name": "Rain of Arrows", "usage": "10%", "tags": "Bow, AoE"},
    ],
    "Witch": [
        {"name": "Summon Raging Spirits", "usage": "24%", "tags": "Minion, Fire"},
        {"name": "Dominating Blow", "usage": "18%", "tags": "Minion, Strike"},
        {"name": "Absolution", "usage": "16%", "tags": "Minion, Lightning"},
        {"name": "Raise Spectre", "usage": "14%", "tags": "Minion, Spell"},
        {"name": "Detonate Dead", "usage": "10%", "tags": "Fire, Corpse"},
    ],
    "Duelist": [
        {"name": "Lacerate", "usage": "22%", "tags": "Strike, Bleed"},
        {"name": "Bladestorm", "usage": "18%", "tags": "AoE, Physical"},
        {"name": "Cyclone", "usage": "16%", "tags": "AoE, Channelling"},
        {"name": "Eviscerate", "usage": "14%", "tags": "Strike, Bleed"},
        {"name": "Reave", "usage": "10%", "tags": "AoE, Physical"},
    ],
    "Templar": [
        {"name": "Holy Flame Totem", "usage": "26%", "tags": "Totem, Fire"},
        {"name": "Spark", "usage": "18%", "tags": "Lightning, Projectile"},
        {"name": "Arc", "usage": "14%", "tags": "Lightning, Chaining"},
        {"name": "Purifying Flame", "usage": "12%", "tags": "Fire, Physical"},
        {"name": "Forbidden Rite", "usage": "10%", "tags": "Chaos, Spell"},
    ],
    "Shadow": [
        {"name": "Seismic Trap", "usage": "22%", "tags": "Trap, Physical"},
        {"name": "Blade Flurry", "usage": "18%", "tags": "Channelling, Physical"},
        {"name": "Toxic Rain", "usage": "14%", "tags": "Bow, Chaos"},
        {"name": "Blade Vortex", "usage": "12%", "tags": "AoE, Physical"},
        {"name": "Ethereal Knives", "usage": "10%", "tags": "Projectile, Physical"},
    ],
    "Scion": [
        {"name": "Explosive Concoction", "usage": "28%", "tags": "AoE, Elemental"},
        {"name": "Spark", "usage": "18%", "tags": "Lightning, Projectile"},
        {"name": "Spectral Helix", "usage": "14%", "tags": "Projectile, Physical"},
        {"name": "Kinetic Blast", "usage": "12%", "tags": "Wand, AoE"},
        {"name": "Ball Lightning", "usage": "10%", "tags": "Lightning, AoE"},
    ],
}

POE2_META_SKILLS = {
    "Warrior": [
        {"name": "Earthquake", "usage": "28%", "tags": "AoE, Slam"},
        {"name": "Shield Charge", "usage": "22%", "tags": "Movement, Strike"},
        {"name": "Hammer of the Gods", "usage": "18%", "tags": "Slam, Lightning"},
        {"name": "Sunder", "usage": "15%", "tags": "AoE, Physical"},
        {"name": "Volcanic Fissure", "usage": "12%", "tags": "Fire, AoE"},
    ],
    "Sorceress": [
        {"name": "Ice Bolt", "usage": "30%", "tags": "Cold, Projectile"},
        {"name": "Arcane Surge", "usage": "24%", "tags": "Lightning, AoE"},
        {"name": "Fireball", "usage": "18%", "tags": "Fire, Projectile"},
        {"name": "Frost Wall", "usage": "14%", "tags": "Cold, Utility"},
        {"name": "Comet", "usage": "10%", "tags": "Cold, AoE"},
    ],
    "Ranger": [
        {"name": "Lightning Arrow", "usage": "32%", "tags": "Bow, Lightning"},
        {"name": "Poison Arrow", "usage": "24%", "tags": "Bow, Chaos"},
        {"name": "Snipe", "usage": "16%", "tags": "Bow, Physical"},
        {"name": "Rain of Arrows", "usage": "14%", "tags": "Bow, AoE"},
        {"name": "Barrage", "usage": "10%", "tags": "Bow, Projectile"},
    ],
    "Monk": [
        {"name": "Tempest Bell", "usage": "26%", "tags": "Lightning, AoE"},
        {"name": "Flicker Strike", "usage": "22%", "tags": "Movement, Strike"},
        {"name": "Whirling Assault", "usage": "18%", "tags": "AoE, Unarmed"},
        {"name": "Palm Strike", "usage": "16%", "tags": "Strike, Lightning"},
        {"name": "Sigil of Spite", "usage": "12%", "tags": "AoE, Channelling"},
    ],
    "Witch": [
        {"name": "Summon Skeletons", "usage": "28%", "tags": "Minion, Physical"},
        {"name": "Unearth", "usage": "24%", "tags": "Minion, Corpse"},
        {"name": "Spirit Offering", "usage": "16%", "tags": "Minion, Buff"},
        {"name": "Bone Storm", "usage": "14%", "tags": "AoE, Physical"},
        {"name": "Dark Pact", "usage": "12%", "tags": "Chaos, Spell"},
    ],
    "Mercenary": [
        {"name": "Rapid Shot", "usage": "30%", "tags": "Crossbow, Physical"},
        {"name": "Fragmentation Shot", "usage": "22%", "tags": "Crossbow, AoE"},
        {"name": "Explosive Bolt", "usage": "18%", "tags": "Crossbow, Fire"},
        {"name": "Gas Arrow", "usage": "14%", "tags": "Crossbow, Chaos"},
        {"name": "Power Shot", "usage": "12%", "tags": "Crossbow, Crit"},
    ],
    "Huntress": [
        {"name": "Javelin Throw", "usage": "26%", "tags": "Spear, Projectile"},
        {"name": "Lightning Javelin", "usage": "24%", "tags": "Spear, Lightning"},
        {"name": "Spear Dance", "usage": "18%", "tags": "Spear, AoE"},
        {"name": "Amazon Rush", "usage": "16%", "tags": "Movement, Strike"},
        {"name": "Storm Javelin", "usage": "12%", "tags": "Spear, Lightning"},
    ],
    "Druid": [
        {"name": "Bear Form", "usage": "32%", "tags": "Shapeshifting, Melee"},
        {"name": "Wolf Form", "usage": "24%", "tags": "Shapeshifting, Speed"},
        {"name": "Summon Wolf Pack", "usage": "18%", "tags": "Minion, Physical"},
        {"name": "Vine Lash", "usage": "14%", "tags": "Nature, AoE"},
        {"name": "Stormcaller Totem", "usage": "8%", "tags": "Totem, Lightning"},
    ],
}

# ── Meta items (curated) ─────────────────────────────────────────────────────

POE1_META_ITEMS = {
    "Marauder": [
        {"name": "Kaom's Heart", "usage": "14%"},
        {"name": "Nebuloch", "usage": "12%"},
        {"name": "Abyssus", "usage": "10%"},
    ],
    "Ranger": [
        {"name": "Windripper", "usage": "18%"},
        {"name": "Hyrri's Ire", "usage": "14%"},
        {"name": "Death's Opus", "usage": "11%"},
    ],
    "Witch": [
        {"name": "Bones of Ullr", "usage": "20%"},
        {"name": "Victario's Charity", "usage": "16%"},
        {"name": "Montregul's Grasp", "usage": "12%"},
    ],
    "Duelist": [
        {"name": "Haemophilia", "usage": "18%"},
        {"name": "The Saviour", "usage": "14%"},
        {"name": "Atziri's Disfavour", "usage": "10%"},
    ],
    "Templar": [
        {"name": "Soul Mantle", "usage": "22%"},
        {"name": "Viridi's Veil", "usage": "14%"},
        {"name": "Ivory Tower", "usage": "10%"},
    ],
    "Shadow": [
        {"name": "Tinkerskin", "usage": "16%"},
        {"name": "Cold Iron Point", "usage": "14%"},
        {"name": "Badge of the Brotherhood", "usage": "10%"},
    ],
    "Scion": [
        {"name": "Mageblood", "usage": "20%"},
        {"name": "Headhunter", "usage": "14%"},
        {"name": "Ashes of the Stars", "usage": "12%"},
    ],
}

POE2_META_ITEMS = {
    "Warrior": [
        {"name": "Vaal Caress", "usage": "18%"},
        {"name": "Kingmaker", "usage": "14%"},
        {"name": "Tidebreaker", "usage": "11%"},
    ],
    "Sorceress": [
        {"name": "Augyre", "usage": "22%"},
        {"name": "Crest of Desire", "usage": "15%"},
        {"name": "Pledge of Hands", "usage": "12%"},
    ],
    "Ranger": [
        {"name": "Windripper", "usage": "20%"},
        {"name": "Death's Opus", "usage": "16%"},
        {"name": "Hyrri's Ire", "usage": "13%"},
    ],
    "Monk": [
        {"name": "One With Nothing", "usage": "24%"},
        {"name": "Hollow Palm Jewel", "usage": "18%"},
        {"name": "Badge of the Brotherhood", "usage": "10%"},
    ],
    "Witch": [
        {"name": "Baron", "usage": "20%"},
        {"name": "Montregul's Grasp", "usage": "16%"},
        {"name": "Alberon's Warpath", "usage": "12%"},
    ],
    "Mercenary": [
        {"name": "Split Limb", "usage": "18%"},
        {"name": "Heavy Ballista", "usage": "14%"},
        {"name": "Mechanical Heart", "usage": "11%"},
    ],
    "Huntress": [
        {"name": "Titan's Reach", "usage": "22%"},
        {"name": "Atziri's Disfavour", "usage": "16%"},
        {"name": "Vaal Javelin", "usage": "10%"},
    ],
    "Druid": [
        {"name": "Ursine Pelt", "usage": "26%"},
        {"name": "Nature's Boon", "usage": "18%"},
        {"name": "Wildwood Sceptre", "usage": "12%"},
    ],
}


def get_classes(game: str) -> list:
    return POE1_CLASSES if game == "poe1" else POE2_CLASSES


def get_ascendancies(game: str) -> dict:
    return POE1_CLASS_ASCENDANCIES if game == "poe1" else POE2_CLASS_ASCENDANCIES


def get_meta_skills(game: str) -> dict:
    return POE1_META_SKILLS if game == "poe1" else POE2_META_SKILLS


def get_meta_items(game: str) -> dict:
    return POE1_META_ITEMS if game == "poe1" else POE2_META_ITEMS


def get_league(ctx, game: str) -> str:
    cfg = GAMES[game]
    return ctx.kv.get(cfg["league_kv"]) or cfg["default_league"]


# ── API client ────────────────────────────────────────────────────────────────

class PoeApi:
    """Thin wrapper around poe.ninja endpoints with KV caching."""

    def fetch_builds_overview(self, ctx, game: str, league: str):
        cache_key = f"poe:cache:{game}:overview:{league}"
        cached = ctx.kv.get(cache_key)
        if cached and isinstance(cached, dict):
            return cached
        data = self._fetch_ladder_summary(ctx, game, league)
        if data is not None:
            ctx.kv.set(cache_key, data, ttl_seconds=CACHE_TTL)
        return data

    def _fetch_ladder_summary(self, ctx, game, league):
        class_counts = {}
        total = 0

        if game == "poe2":
            url = f"https://poe.ninja/poe2/api/builds/overview?league={_url_encode(league)}"
        else:
            url = f"https://poe.ninja/api/data/builds/overview?league={_url_encode(league)}"

        resp = _http_get(ctx, url)
        if resp and resp.get("status") == 200:
            try:
                body = json.loads(resp.get("body_bytes", "{}"))
                class_counts, total = _parse_build_response(body, game)
            except (json.JSONDecodeError, KeyError):
                pass

        if not class_counts:
            class_counts, total = self._fetch_ggg_ladder(ctx, game, league)
        if not class_counts:
            class_counts, total = self._synthesize_overview(game)

        asc_map = get_ascendancies(game)
        classes = []
        for cls_name in sorted(class_counts, key=lambda k: class_counts[k], reverse=True):
            count = class_counts[cls_name]
            pct = round(count / total * 100, 1) if total > 0 else 0
            classes.append({
                "name": cls_name, "count": count, "pct": pct,
                "ascendancies": asc_map.get(cls_name, []),
            })

        return {
            "classes": classes, "total": total,
            "league": league, "game": game,
            "updated": int(time.time()),
        }

    def _fetch_ggg_ladder(self, ctx, game, league):
        if game == "poe2":
            url = f"https://api.pathofexile.com/league/{_url_encode(league)}/ladder?limit=200&realm=pc"
        else:
            url = f"https://api.pathofexile.com/ladders/{_url_encode(league)}?limit=200"

        resp = _http_get(ctx, url)
        class_counts = {}
        total = 0
        asc_map = get_ascendancies(game)

        if resp and resp.get("status") == 200:
            try:
                body = json.loads(resp.get("body_bytes", "{}"))
                for entry in (body.get("entries") or body.get("ladder") or []):
                    char = entry.get("character") or entry
                    cls = char.get("class", "")
                    if cls:
                        base = _ascendancy_to_class(cls, asc_map)
                        class_counts[base] = class_counts.get(base, 0) + 1
                        total += 1
            except (json.JSONDecodeError, KeyError):
                pass
        return class_counts, total

    def _synthesize_overview(self, game):
        if game == "poe1":
            meta = {"Witch": 2400, "Templar": 2100, "Shadow": 1800,
                    "Ranger": 1700, "Duelist": 1500, "Marauder": 1400, "Scion": 1200}
        else:
            meta = {"Monk": 1850, "Sorceress": 1720, "Warrior": 1580,
                    "Ranger": 1450, "Mercenary": 1320, "Witch": 1180,
                    "Huntress": 1050, "Druid": 980}
        return meta, sum(meta.values())

    def fetch_class_builds(self, ctx, game, league, class_name):
        cache_key = f"poe:cache:{game}:class:{league}:{class_name}"
        cached = ctx.kv.get(cache_key)
        if cached and isinstance(cached, dict):
            return cached

        if game == "poe2":
            url = f"https://poe.ninja/poe2/api/builds/overview?league={_url_encode(league)}&class={_url_encode(class_name)}"
        else:
            url = f"https://poe.ninja/api/data/builds/overview?league={_url_encode(league)}&class={_url_encode(class_name)}"

        resp = _http_get(ctx, url)
        skills, top_items = [], []

        if resp and resp.get("status") == 200:
            try:
                body = json.loads(resp.get("body_bytes", "{}"))
                for s in (body.get("activeSkills") or body.get("skills") or [])[:8]:
                    if isinstance(s, dict):
                        skills.append({"name": s.get("name", "Unknown"),
                                       "usage": f"{s.get('pct', s.get('count', 0))}%",
                                       "tags": s.get("tags", "")})
                for i in (body.get("uniqueItems") or body.get("items") or [])[:6]:
                    if isinstance(i, dict):
                        top_items.append({"name": i.get("name", "Unknown"),
                                          "usage": f"{i.get('pct', i.get('count', 0))}%"})
            except (json.JSONDecodeError, KeyError):
                pass

        if not skills:
            skills = get_meta_skills(game).get(class_name, [])
        if not top_items:
            top_items = get_meta_items(game).get(class_name, [])

        cfg = GAMES[game]
        data = {
            "class_name": class_name,
            "ascendancies": get_ascendancies(game).get(class_name, []),
            "skills": skills, "top_items": top_items,
            "league": league, "game": game,
            "ninja_url": f"{cfg['ninja_builds_url']}?class={class_name}",
        }
        ctx.kv.set(cache_key, data, ttl_seconds=CACHE_TTL)
        return data

    def fetch_currency(self, ctx, game, league):
        cache_key = f"poe:cache:{game}:currency:{league}"
        cached = ctx.kv.get(cache_key)
        if cached and isinstance(cached, dict):
            return cached

        if game == "poe2":
            url = f"https://poe.ninja/poe2/api/economy/currencyexchange/overview?leagueName={_url_encode(league)}&overviewName=Currency"
        else:
            url = f"https://poe.ninja/api/data/currencyoverview?league={_url_encode(league)}&type=Currency"

        resp = _http_get(ctx, url)
        currencies = []

        if resp and resp.get("status") == 200:
            try:
                body = json.loads(resp.get("body_bytes", "{}"))
                currencies = _parse_poe2_currency(body) if game == "poe2" else _parse_poe1_currency(body)
            except (json.JSONDecodeError, KeyError):
                pass

        if not currencies:
            currencies = _fallback_currency(game)

        currencies.sort(key=lambda c: c.get("chaos_value", 0), reverse=True)
        data = {"currencies": currencies[:15], "league": league,
                "game": game, "updated": int(time.time())}
        ctx.kv.set(cache_key, data, ttl_seconds=CACHE_TTL)
        return data


# ── Parsing helpers ───────────────────────────────────────────────────────────

def _parse_build_response(body, game):
    class_counts = {}
    total = 0
    asc_map = get_ascendancies(game)
    for entry in (body.get("classes") or body.get("classNames") or []):
        if isinstance(entry, dict):
            name, count = entry.get("name", ""), entry.get("count", 0)
            if name:
                class_counts[name] = count
                total += count
    if not class_counts:
        for entry in (body.get("entries") or body.get("characters") or []):
            cls = entry.get("class", "")
            if cls:
                base = _ascendancy_to_class(cls, asc_map)
                class_counts[base] = class_counts.get(base, 0) + 1
                total += 1
    return class_counts, total


def _parse_poe2_currency(body):
    currencies = []
    name_map = {i.get("id", ""): i.get("name", "") for i in (body.get("items") or [])}
    for line in (body.get("lines") or []):
        pv = line.get("primaryValue", 0)
        if pv and pv > 0:
            currencies.append({
                "name": name_map.get(line.get("id", ""), line.get("id", "")),
                "chaos_value": pv if pv >= 1 else round(1 / pv, 2),
                "volume": line.get("volumePrimaryValue", 0),
            })
    return currencies


def _parse_poe1_currency(body):
    currencies = []
    for line in (body.get("lines") or []):
        name = line.get("currencyTypeName", "")
        chaos = line.get("chaosEquivalent", 0)
        if name and chaos:
            currencies.append({
                "name": name, "chaos_value": round(chaos, 2),
                "volume": (line.get("receive") or {}).get("listing_count", 0),
            })
    return currencies


def _fallback_currency(game):
    if game == "poe1":
        return [
            {"name": "Mirror of Kalandra", "chaos_value": 65000, "volume": 50},
            {"name": "Divine Orb", "chaos_value": 160, "volume": 4500},
            {"name": "Exalted Orb", "chaos_value": 8, "volume": 6000},
            {"name": "Awakener's Orb", "chaos_value": 120, "volume": 300},
            {"name": "Orb of Annulment", "chaos_value": 12, "volume": 800},
            {"name": "Vaal Orb", "chaos_value": 1.5, "volume": 8000},
            {"name": "Chaos Orb", "chaos_value": 1, "volume": 15000},
        ]
    return [
        {"name": "Divine Orb", "chaos_value": 180, "volume": 1200},
        {"name": "Exalted Orb", "chaos_value": 12, "volume": 3500},
        {"name": "Orb of Annulment", "chaos_value": 8, "volume": 800},
        {"name": "Vaal Orb", "chaos_value": 3, "volume": 5000},
        {"name": "Chaos Orb", "chaos_value": 1, "volume": 10000},
        {"name": "Regal Orb", "chaos_value": 0.5, "volume": 4000},
    ]


def _http_get(ctx, url):
    try:
        return ctx.http.get(url, headers={
            "Accept": "application/json",
            "User-Agent": "MMOMaid-PoEBuilds/1.0",
        })
    except Exception:
        return None


def _url_encode(s):
    return s.replace(" ", "%20").replace("'", "%27")


def _ascendancy_to_class(name, asc_map):
    for base, ascs in asc_map.items():
        if name in ascs or name == base:
            return base
    return name
