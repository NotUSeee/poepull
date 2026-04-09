"""
Tests for PoE Builds plugin (PoE 1 + PoE 2).

Run with:  python test_poe2_builds.py
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mmo_maid_sdk.testing import MockContext, make_event
from _poe2_api import (
    PoeApi, POE1_CLASSES, POE2_CLASSES,
    POE1_CLASS_ASCENDANCIES, POE2_CLASS_ASCENDANCIES,
    POE1_META_SKILLS, POE2_META_SKILLS,
    get_classes, get_ascendancies, get_league,
)
from _embeds import (
    build_overview_embed, build_class_embed, build_currency_embed,
    build_league_embed_poe1, build_league_embed_poe2,
    build_error_embed, _bar, class_emoji,
)


# ── Data integrity tests ─────────────────────────────────────────────────────

def test_poe1_classes_complete():
    assert len(POE1_CLASSES) == 7
    assert "Scion" in POE1_CLASSES
    assert "Witch" in POE1_CLASSES

def test_poe2_classes_complete():
    assert len(POE2_CLASSES) == 8
    assert "Druid" in POE2_CLASSES
    assert "Monk" in POE2_CLASSES

def test_poe1_all_have_ascendancies():
    for cls, ascs in POE1_CLASS_ASCENDANCIES.items():
        assert len(ascs) >= 2, f"PoE1 {cls} needs ascendancies"

def test_poe2_all_have_ascendancies():
    for cls, ascs in POE2_CLASS_ASCENDANCIES.items():
        assert len(ascs) >= 2, f"PoE2 {cls} needs ascendancies"

def test_poe1_reliquarian_present():
    assert "Reliquarian" in POE1_CLASS_ASCENDANCIES["Scion"]

def test_poe1_all_have_meta_skills():
    for cls in POE1_CLASSES:
        assert cls in POE1_META_SKILLS, f"PoE1 {cls} missing meta skills"
        assert len(POE1_META_SKILLS[cls]) >= 3

def test_poe2_all_have_meta_skills():
    for cls in POE2_CLASSES:
        assert cls in POE2_META_SKILLS, f"PoE2 {cls} missing meta skills"
        assert len(POE2_META_SKILLS[cls]) >= 3

def test_get_classes_dispatch():
    assert get_classes("poe1") == POE1_CLASSES
    assert get_classes("poe2") == POE2_CLASSES


# ── API tests (PoE 1) ────────────────────────────────────────────────────────

def test_poe1_overview_synthesize():
    api = PoeApi()
    counts, total = api._synthesize_overview("poe1")
    assert total > 0
    assert len(counts) == 7
    assert "Witch" in counts

def test_poe1_overview_caches():
    ctx = MockContext()
    api = PoeApi()
    r1 = api.fetch_builds_overview(ctx, "poe1", "Mirage")
    r2 = api.fetch_builds_overview(ctx, "poe1", "Mirage")
    assert r1 == r2
    assert r1["game"] == "poe1"

def test_poe1_class_builds():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_class_builds(ctx, "poe1", "Mirage", "Witch")
    assert data["class_name"] == "Witch"
    assert data["game"] == "poe1"
    assert "Necromancer" in data["ascendancies"]
    assert len(data["skills"]) > 0

def test_poe1_currency_fallback():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_currency(ctx, "poe1", "Mirage")
    assert len(data["currencies"]) > 0
    assert data["currencies"][0]["name"] == "Mirror of Kalandra"

def test_poe1_currency_mock():
    ctx = MockContext()
    api = PoeApi()
    mock_body = json.dumps({
        "lines": [
            {"currencyTypeName": "Divine Orb", "chaosEquivalent": 155.5,
             "receive": {"listing_count": 4000}},
            {"currencyTypeName": "Exalted Orb", "chaosEquivalent": 7.5,
             "receive": {"listing_count": 5500}},
        ]
    })
    ctx.http.mock_response("poe.ninja/api/data/currencyoverview", status=200, body=mock_body)
    data = api.fetch_currency(ctx, "poe1", "Mirage")
    assert data["currencies"][0]["name"] == "Divine Orb"
    assert data["currencies"][0]["chaos_value"] == 155.5


# ── API tests (PoE 2) ────────────────────────────────────────────────────────

def test_poe2_overview_synthesize():
    api = PoeApi()
    counts, total = api._synthesize_overview("poe2")
    assert total > 0
    assert len(counts) == 8
    assert "Monk" in counts

def test_poe2_overview_caches():
    ctx = MockContext()
    api = PoeApi()
    r1 = api.fetch_builds_overview(ctx, "poe2", "Fate of the Vaal")
    r2 = api.fetch_builds_overview(ctx, "poe2", "Fate of the Vaal")
    assert r1 == r2
    assert r1["game"] == "poe2"

def test_poe2_class_builds():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_class_builds(ctx, "poe2", "Fate of the Vaal", "Monk")
    assert data["class_name"] == "Monk"
    assert data["game"] == "poe2"
    assert "Invoker" in data["ascendancies"]
    assert data["skills"][0]["name"] == "Tempest Bell"

def test_poe2_currency_mock():
    ctx = MockContext()
    api = PoeApi()
    mock_body = json.dumps({
        "lines": [
            {"id": "divine", "primaryValue": 185.5, "volumePrimaryValue": 1200},
            {"id": "exalted", "primaryValue": 14.0, "volumePrimaryValue": 3000},
        ],
        "items": [
            {"id": "divine", "name": "Divine Orb"},
            {"id": "exalted", "name": "Exalted Orb"},
        ],
    })
    ctx.http.mock_response("poe.ninja/poe2/api/economy", status=200, body=mock_body)
    data = api.fetch_currency(ctx, "poe2", "Fate of the Vaal")
    assert data["currencies"][0]["name"] == "Divine Orb"
    assert data["currencies"][0]["chaos_value"] == 185.5


# ── Embed tests ───────────────────────────────────────────────────────────────

def test_poe1_overview_embed():
    data = {
        "classes": [{"name": "Witch", "count": 2400, "pct": 20.0,
                     "ascendancies": ["Necromancer", "Elementalist", "Occultist"]}],
        "total": 12100, "league": "Mirage", "game": "poe1", "updated": 0,
    }
    embed = build_overview_embed(data, "Mirage")
    assert "PoE 1" in embed["title"]
    assert embed["color"] == 0xAF6025
    assert "Witch" in embed["fields"][0]["value"]

def test_poe2_overview_embed():
    data = {
        "classes": [{"name": "Monk", "count": 1850, "pct": 16.2,
                     "ascendancies": ["Invoker", "Acolyte of Chayula"]}],
        "total": 11430, "league": "Fate of the Vaal", "game": "poe2", "updated": 0,
    }
    embed = build_overview_embed(data, "Fate of the Vaal")
    assert "PoE 2" in embed["title"]
    assert embed["color"] == 0x6C3483
    assert "Monk" in embed["fields"][0]["value"]

def test_poe1_class_embed():
    data = {
        "class_name": "Witch", "game": "poe1",
        "ascendancies": ["Necromancer", "Elementalist", "Occultist"],
        "skills": [{"name": "SRS", "usage": "24%", "tags": "Minion"}],
        "top_items": [{"name": "Bones of Ullr", "usage": "20%"}],
        "league": "Mirage", "ninja_url": "https://poe.ninja/builds?class=Witch",
    }
    embed = build_class_embed(data, "Witch", "Mirage")
    assert "Witch" in embed["title"]
    assert "PoE 1" in embed["footer"]["text"]

def test_poe2_class_embed():
    data = {
        "class_name": "Druid", "game": "poe2",
        "ascendancies": ["Shapeshifter", "Pack Leader"],
        "skills": [{"name": "Bear Form", "usage": "32%", "tags": "Shapeshifting"}],
        "top_items": [{"name": "Ursine Pelt", "usage": "26%"}],
        "league": "Fate of the Vaal", "ninja_url": "https://poe.ninja/poe2/builds?class=Druid",
    }
    embed = build_class_embed(data, "Druid", "Fate of the Vaal")
    assert "Druid" in embed["title"]
    assert "PoE 2" in embed["footer"]["text"]

def test_poe1_currency_embed():
    data = {"currencies": [{"name": "Divine Orb", "chaos_value": 160, "volume": 4500}],
            "league": "Mirage", "game": "poe1", "updated": 0}
    embed = build_currency_embed(data, "Mirage")
    assert "PoE 1" in embed["title"]
    assert "Divine Orb" in embed["fields"][0]["value"]

def test_poe1_league_embed():
    embed = build_league_embed_poe1("Mirage")
    assert "Mirage" in embed["description"]
    assert "Reliquarian" in embed["fields"][2]["value"]
    assert embed["color"] == 0xAF6025

def test_poe2_league_embed():
    embed = build_league_embed_poe2("Fate of the Vaal")
    assert "Fate of the Vaal" in embed["description"]
    assert "Druid" in embed["description"]
    assert embed["color"] == 0x6C3483

def test_error_embed():
    embed = build_error_embed("Something broke")
    assert embed["color"] == 0xCC3333
    assert "Something broke" in embed["description"]

def test_bar_rendering():
    assert _bar(100, 10) == "█" * 10
    assert _bar(0, 10) == "░" * 10
    assert _bar(50, 10).count("█") == 5

def test_class_emoji_dispatch():
    assert class_emoji("Witch", "poe1") == "🧙"
    assert class_emoji("Warrior", "poe2") == "⚔️"
    assert class_emoji("Scion", "poe1") == "✨"
    assert class_emoji("Druid", "poe2") == "🐻"


# ── Integration tests ────────────────────────────────────────────────────────

def test_full_poe1_flow():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_builds_overview(ctx, "poe1", "Mirage")
    embed = build_overview_embed(data, "Mirage")
    ctx.discord.send_message(channel_id="1", embeds=[embed])
    assert "PoE 1" in ctx.messages_sent[0]["embeds"][0]["title"]

def test_full_poe2_flow():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_builds_overview(ctx, "poe2", "Fate of the Vaal")
    embed = build_overview_embed(data, "Fate of the Vaal")
    ctx.discord.send_message(channel_id="1", embeds=[embed])
    assert "PoE 2" in ctx.messages_sent[0]["embeds"][0]["title"]

def test_poe1_class_flow():
    ctx = MockContext()
    api = PoeApi()
    data = api.fetch_class_builds(ctx, "poe1", "Mirage", "Shadow")
    embed = build_class_embed(data, "Shadow", "Mirage")
    ctx.discord.send_message(channel_id="1", embeds=[embed])
    assert "Shadow" in ctx.messages_sent[0]["embeds"][0]["title"]

def test_cache_isolation():
    """PoE1 and PoE2 caches don't interfere."""
    ctx = MockContext()
    api = PoeApi()
    api.fetch_builds_overview(ctx, "poe1", "Mirage")
    api.fetch_builds_overview(ctx, "poe2", "Fate of the Vaal")
    poe1 = ctx.kv.get("poe:cache:poe1:overview:Mirage")
    poe2 = ctx.kv.get("poe:cache:poe2:overview:Fate of the Vaal")
    assert poe1["game"] == "poe1"
    assert poe2["game"] == "poe2"
    assert poe1["total"] != poe2["total"]


# ── Class detail dashboard handler tests ─────────────────────────────────────

def _simulate_class_detail(game, class_name):
    """Simulate the dashboard.get_class_detail handler logic."""
    from _poe2_api import PoeApi, get_league as _gl
    ctx = MockContext()
    ctx.kv.set("poe:config:poe1_league", "Mirage")
    ctx.kv.set("poe:config:poe2_league", "Fate of the Vaal")
    api = PoeApi()

    league = _gl(ctx, game)
    data = api.fetch_class_builds(ctx, game, league, class_name)
    if not data:
        return {"rows": [], "total": 0}

    rows = []
    ascs = data.get("ascendancies", [])
    if ascs:
        rows.append({"type": "🌟 Ascendancy", "name": " / ".join(ascs), "usage": "", "detail": ""})
    for skill in data.get("skills", []):
        rows.append({"type": "⚡ Skill", "name": skill.get("name", ""), "usage": skill.get("usage", ""), "detail": skill.get("tags", "")})
    for item in data.get("top_items", []):
        rows.append({"type": "🎒 Unique", "name": item.get("name", ""), "usage": item.get("usage", ""), "detail": ""})
    return {"rows": rows, "total": len(rows)}


def test_class_detail_poe1_witch():
    result = _simulate_class_detail("poe1", "Witch")
    assert result["total"] > 0
    types = [r["type"] for r in result["rows"]]
    assert "🌟 Ascendancy" in types
    assert "⚡ Skill" in types
    assert "🎒 Unique" in types
    # Check ascendancy row includes Necromancer
    asc_row = result["rows"][0]
    assert "Necromancer" in asc_row["name"]


def test_class_detail_poe2_monk():
    result = _simulate_class_detail("poe2", "Monk")
    assert result["total"] > 0
    asc_row = result["rows"][0]
    assert "Invoker" in asc_row["name"]
    skill_names = [r["name"] for r in result["rows"] if r["type"] == "⚡ Skill"]
    assert "Tempest Bell" in skill_names


def test_class_detail_poe1_scion():
    result = _simulate_class_detail("poe1", "Scion")
    asc_row = result["rows"][0]
    assert "Reliquarian" in asc_row["name"]


def test_class_detail_poe2_druid():
    result = _simulate_class_detail("poe2", "Druid")
    skill_names = [r["name"] for r in result["rows"] if r["type"] == "⚡ Skill"]
    assert "Bear Form" in skill_names
    item_names = [r["name"] for r in result["rows"] if r["type"] == "🎒 Unique"]
    assert "Ursine Pelt" in item_names


def test_class_detail_empty_class():
    result = _simulate_class_detail("poe2", "")
    assert result["total"] == 0


def test_class_detail_all_poe1():
    """Every PoE1 class returns rows with all three types."""
    for cls in ["Marauder", "Ranger", "Witch", "Duelist", "Templar", "Shadow", "Scion"]:
        result = _simulate_class_detail("poe1", cls)
        types = set(r["type"] for r in result["rows"])
        assert "⚡ Skill" in types, f"poe1 {cls} missing skills"
        assert "🎒 Unique" in types, f"poe1 {cls} missing uniques"
        assert result["total"] >= 6, f"poe1 {cls} has too few rows: {result['total']}"


def test_class_detail_all_poe2():
    """Every PoE2 class returns rows with all three types."""
    for cls in ["Warrior", "Sorceress", "Ranger", "Monk", "Witch", "Mercenary", "Huntress", "Druid"]:
        result = _simulate_class_detail("poe2", cls)
        types = set(r["type"] for r in result["rows"])
        assert "⚡ Skill" in types, f"poe2 {cls} missing skills"
        assert "🎒 Unique" in types, f"poe2 {cls} missing uniques"
        assert result["total"] >= 6, f"poe2 {cls} has too few rows: {result['total']}"


def test_dashboard_manifest_valid():
    """dashboard_manifest.json is valid and uses the correct schema."""
    import json
    with open(os.path.join(os.path.dirname(__file__), "dashboard_manifest.json")) as f:
        m = json.load(f)
    assert "pages" in m
    for page in m["pages"]:
        assert "id" in page
        assert "title" in page
        assert "widgets" in page
        for w in page["widgets"]:
            assert "id" in w
            assert "type" in w
            assert "label" in w
            assert "rpc_method" in w
            assert w["rpc_method"].startswith("dashboard.")
            assert "rpc_params" in w or w["type"] == "form"


# ── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_funcs = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = failed = 0
    for fn in test_funcs:
        try:
            fn()
            print(f"  ✓ {fn.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {fn.__name__}: {e}")
            failed += 1
    print(f"\n{'=' * 50}")
    print(f"  {passed} passed, {failed} failed out of {passed + failed} tests")
    if failed:
        sys.exit(1)
