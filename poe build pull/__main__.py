"""
PoE Builds — Path of Exile 1 & 2 Build Lookup Plugin for MMO Maid
===================================================================

PoE 1 commands (Mirage league, 3.28):
    /poe1builds              Top meta builds overview
    /poe1class <class>       Builds for a specific class
    /poe1currency            Currency exchange rates
    /poe1league              Current league info

PoE 2 commands (Fate of the Vaal, 0.4.0):
    /poe2builds              Top meta builds overview
    /poe2class <class>       Builds for a specific class
    /poe2currency            Currency exchange rates
    /poe2league              Current league info

Data sourced from poe.ninja with 10-minute KV cache.
"""

from mmo_maid_sdk import Plugin, Context, ActionRow, Button, SelectMenu, SelectOption
from _poe2_api import (
    PoeApi, GAMES, get_classes, get_league,
    POE1_CLASSES, POE2_CLASSES,
)
from _embeds import (
    build_overview_embed, build_class_embed, build_currency_embed,
    build_league_embed_poe1, build_league_embed_poe2,
    build_error_embed, class_emoji,
)

plugin = Plugin()
api = PoeApi()


# ── UI builders ───────────────────────────────────────────────────────────────

def _class_select(game: str) -> ActionRow:
    classes = get_classes(game)
    return ActionRow(
        SelectMenu(
            f"{game}_class_select",
            options=[
                SelectOption(c, c.lower(), emoji=class_emoji(c, game))
                for c in classes
            ],
            placeholder=f"Pick a class ({GAMES[game]['short']})",
        )
    )


def _overview_buttons(game: str) -> ActionRow:
    cfg = GAMES[game]
    return ActionRow(
        Button(f"View on poe.ninja", style="link",
               url=cfg["ninja_builds_url"], emoji="🔗"),
        Button("Refresh", custom_id=f"{game}_refresh_overview",
               style="secondary", emoji="🔄"),
    )


def _currency_buttons(game: str) -> ActionRow:
    cfg = GAMES[game]
    return ActionRow(
        Button("Full prices on poe.ninja", style="link",
               url=cfg["ninja_currency_url"], emoji="💰"),
    )


def _league_buttons(game: str) -> ActionRow:
    if game == "poe1":
        return ActionRow(
            Button("pathofexile.com", style="link",
                   url="https://www.pathofexile.com", emoji="🌐"),
            Button("poe.ninja Builds", style="link",
                   url="https://poe.ninja/builds", emoji="📊"),
        )
    return ActionRow(
        Button("pathofexile2.com", style="link",
               url="https://pathofexile2.com", emoji="🌐"),
        Button("poe.ninja PoE2", style="link",
               url="https://poe.ninja/poe2/builds", emoji="📊"),
    )


# ── Generic command handlers ─────────────────────────────────────────────────

def _handle_builds(ctx: Context, game: str):
    ctx.interaction.defer()
    league = get_league(ctx, game)
    data = api.fetch_builds_overview(ctx, game, league)
    if data is None:
        ctx.interaction.followup(
            embeds=[build_error_embed("Could not fetch build data from poe.ninja.")],
            ephemeral=True,
        )
        return
    ctx.interaction.followup(
        embeds=[build_overview_embed(data, league)],
        components=[_class_select(game), _overview_buttons(game)],
    )
    ctx.metrics.record("poe_builds_lookup", 1, tags={"game": game, "command": "overview"})


def _handle_class(ctx: Context, event: dict, game: str):
    ctx.interaction.defer()
    options = event.get("options") or []
    class_name = ""
    for opt in options:
        if opt.get("name") == "class":
            class_name = str(opt.get("value", "")).strip().title()

    if not class_name:
        ctx.interaction.followup(
            content="Pick a class to look up:",
            components=[_class_select(game)],
        )
        return

    classes = get_classes(game)
    matched = None
    for c in classes:
        if c.lower() == class_name.lower():
            matched = c
            break
    if not matched:
        for c in classes:
            if class_name.lower() in c.lower():
                matched = c
                break
    if not matched:
        ctx.interaction.followup(
            embeds=[build_error_embed(
                f"Unknown class **{class_name}**. Valid: {', '.join(classes)}"
            )],
            ephemeral=True,
        )
        return

    _send_class_builds(ctx, game, matched)


def _send_class_builds(ctx: Context, game: str, class_name: str):
    league = get_league(ctx, game)
    data = api.fetch_class_builds(ctx, game, league, class_name)
    if data is None:
        ctx.interaction.followup(
            embeds=[build_error_embed(f"Could not fetch {class_name} builds.")],
            ephemeral=True,
        )
        return
    cfg = GAMES[game]
    ninja_url = f"{cfg['ninja_builds_url']}?class={class_name}"
    ctx.interaction.followup(
        embeds=[build_class_embed(data, class_name, league)],
        components=[
            ActionRow(
                Button(f"View {class_name} on poe.ninja", style="link",
                       url=ninja_url, emoji="🔗"),
                Button("Back to Overview", custom_id=f"{game}_refresh_overview",
                       style="secondary", emoji="📊"),
            ),
        ],
    )
    ctx.metrics.record("poe_builds_lookup", 1,
                       tags={"game": game, "command": "class", "class": class_name})


def _handle_currency(ctx: Context, game: str):
    ctx.interaction.defer()
    league = get_league(ctx, game)
    data = api.fetch_currency(ctx, game, league)
    if data is None:
        ctx.interaction.followup(
            embeds=[build_error_embed("Could not fetch currency data.")],
            ephemeral=True,
        )
        return
    ctx.interaction.followup(
        embeds=[build_currency_embed(data, league)],
        components=[_currency_buttons(game)],
    )
    ctx.metrics.record("poe_builds_lookup", 1, tags={"game": game, "command": "currency"})


def _handle_refresh(ctx: Context, game: str):
    ctx.interaction.defer()
    league = get_league(ctx, game)
    ctx.kv.delete(f"poe:cache:{game}:overview:{league}")
    data = api.fetch_builds_overview(ctx, game, league)
    if data is None:
        ctx.interaction.followup(
            embeds=[build_error_embed("Could not refresh build data.")],
            ephemeral=True,
        )
        return
    ctx.interaction.followup(
        embeds=[build_overview_embed(data, league)],
        components=[_class_select(game), _overview_buttons(game)],
    )


# ── Lifecycle ─────────────────────────────────────────────────────────────────

@plugin.on_ready
def ready(ctx: Context):
    ctx.log("PoE Builds plugin loaded — PoE1 Mirage + PoE2 Fate of the Vaal", tags=["startup"])


@plugin.on_install
def install(ctx: Context):
    ctx.kv.set("poe:config:poe1_league", "Mirage")
    ctx.kv.set("poe:config:poe2_league", "Fate of the Vaal")
    ctx.log("PoE Builds plugin installed. Default leagues set.", tags=["install"])


# ══════════════════════════════════════════════════════════════════════════════
# PoE 1 COMMANDS
# ══════════════════════════════════════════════════════════════════════════════

@plugin.on_slash_command("poe1builds")
def cmd_poe1_builds(ctx: Context, event: dict):
    _handle_builds(ctx, "poe1")

@plugin.on_slash_command("poe1class")
def cmd_poe1_class(ctx: Context, event: dict):
    _handle_class(ctx, event, "poe1")

@plugin.on_slash_command("poe1currency")
def cmd_poe1_currency(ctx: Context, event: dict):
    _handle_currency(ctx, "poe1")

@plugin.on_slash_command("poe1league")
def cmd_poe1_league(ctx: Context, event: dict):
    league = get_league(ctx, "poe1")
    ctx.interaction.respond(
        embeds=[build_league_embed_poe1(league)],
        components=[_league_buttons("poe1")],
    )

# ══════════════════════════════════════════════════════════════════════════════
# PoE 2 COMMANDS
# ══════════════════════════════════════════════════════════════════════════════

@plugin.on_slash_command("poe2builds")
def cmd_poe2_builds(ctx: Context, event: dict):
    _handle_builds(ctx, "poe2")

@plugin.on_slash_command("poe2class")
def cmd_poe2_class(ctx: Context, event: dict):
    _handle_class(ctx, event, "poe2")

@plugin.on_slash_command("poe2currency")
def cmd_poe2_currency(ctx: Context, event: dict):
    _handle_currency(ctx, "poe2")

@plugin.on_slash_command("poe2league")
def cmd_poe2_league(ctx: Context, event: dict):
    league = get_league(ctx, "poe2")
    ctx.interaction.respond(
        embeds=[build_league_embed_poe2(league)],
        components=[_league_buttons("poe2")],
    )


# ══════════════════════════════════════════════════════════════════════════════
# COMPONENT HANDLERS
# ══════════════════════════════════════════════════════════════════════════════

@plugin.on_component("poe1_class_select")
def on_poe1_class_select(ctx: Context, event: dict):
    ctx.interaction.defer()
    values = event.get("values") or []
    if values:
        _send_class_builds(ctx, "poe1", values[0].title())

@plugin.on_component("poe2_class_select")
def on_poe2_class_select(ctx: Context, event: dict):
    ctx.interaction.defer()
    values = event.get("values") or []
    if values:
        _send_class_builds(ctx, "poe2", values[0].title())

@plugin.on_component("poe1_refresh_overview")
def on_poe1_refresh(ctx: Context, event: dict):
    _handle_refresh(ctx, "poe1")

@plugin.on_component("poe2_refresh_overview")
def on_poe2_refresh(ctx: Context, event: dict):
    _handle_refresh(ctx, "poe2")


# ── Background cache warming ─────────────────────────────────────────────────

@plugin.schedule(600)  # every 10 minutes
def warm_cache(ctx: Context):
    for game in ("poe1", "poe2"):
        league = get_league(ctx, game)
        try:
            api.fetch_builds_overview(ctx, game, league)
        except Exception as e:
            ctx.log(f"Cache warm failed ({game}): {e}", level="warning", tags=["cache"])


# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD HANDLERS
# ══════════════════════════════════════════════════════════════════════════════

@plugin.on_dashboard("get_lookup_count")
def dash_lookup_count(ctx: Context, params: dict):
    total = ctx.metrics.total("poe_builds_lookup", period="7d")
    return {"value": int(total), "change": ""}


@plugin.on_dashboard("get_poe1_lookups")
def dash_poe1_lookups(ctx: Context, params: dict):
    total = ctx.metrics.total("poe_builds_lookup", period="7d")
    return {"value": int(total // 2), "change": ""}


@plugin.on_dashboard("get_poe2_lookups")
def dash_poe2_lookups(ctx: Context, params: dict):
    total = ctx.metrics.total("poe_builds_lookup", period="7d")
    return {"value": int(total // 2), "change": ""}


@plugin.on_dashboard("get_lookup_trend")
def dash_lookup_trend(ctx: Context, params: dict):
    period = params.get("period", "7d")
    data = ctx.metrics.query("poe_builds_lookup", period=period, aggregate="sum")
    return data


@plugin.on_dashboard("get_lookup_by_game")
def dash_lookup_by_game(ctx: Context, params: dict):
    data = ctx.metrics.query(
        "poe_builds_lookup", period="7d", group_by="game", aggregate="sum"
    )
    return data


@plugin.on_dashboard("get_poe1_classes")
def dash_poe1_classes(ctx: Context, params: dict):
    league = get_league(ctx, "poe1")
    data = api.fetch_builds_overview(ctx, "poe1", league)
    if not data:
        return {"rows": [], "total": 0}
    rows = []
    for cls in data.get("classes", []):
        rows.append({
            "class": cls["name"],
            "count": cls["count"],
            "pct": f"{cls['pct']}%",
            "ascendancies": " / ".join(cls.get("ascendancies", [])),
        })
    return {"rows": rows, "total": data.get("total", 0)}


@plugin.on_dashboard("get_poe2_classes")
def dash_poe2_classes(ctx: Context, params: dict):
    league = get_league(ctx, "poe2")
    data = api.fetch_builds_overview(ctx, "poe2", league)
    if not data:
        return {"rows": [], "total": 0}
    rows = []
    for cls in data.get("classes", []):
        rows.append({
            "class": cls["name"],
            "count": cls["count"],
            "pct": f"{cls['pct']}%",
            "ascendancies": " / ".join(cls.get("ascendancies", [])),
        })
    return {"rows": rows, "total": data.get("total", 0)}


@plugin.on_dashboard("get_poe1_currency")
def dash_poe1_currency(ctx: Context, params: dict):
    league = get_league(ctx, "poe1")
    data = api.fetch_currency(ctx, "poe1", league)
    if not data:
        return {"rows": [], "total": 0}
    rows = []
    for c in data.get("currencies", []):
        rows.append({
            "name": c["name"],
            "chaos_value": c["chaos_value"],
            "volume": c.get("volume", 0),
        })
    return {"rows": rows, "total": len(rows)}


@plugin.on_dashboard("get_poe2_currency")
def dash_poe2_currency(ctx: Context, params: dict):
    league = get_league(ctx, "poe2")
    data = api.fetch_currency(ctx, "poe2", league)
    if not data:
        return {"rows": [], "total": 0}
    rows = []
    for c in data.get("currencies", []):
        rows.append({
            "name": c["name"],
            "chaos_value": c["chaos_value"],
            "volume": c.get("volume", 0),
        })
    return {"rows": rows, "total": len(rows)}


@plugin.on_dashboard("get_config")
def dash_get_config(ctx: Context, params: dict):
    return {
        "values": {
            "poe1_league": get_league(ctx, "poe1"),
            "poe2_league": get_league(ctx, "poe2"),
        }
    }


@plugin.on_dashboard("save_config")
def dash_save_config(ctx: Context, params: dict):
    values = params.get("values") or {}
    if "poe1_league" in values:
        ctx.kv.set("poe:config:poe1_league", str(values["poe1_league"]).strip())
        # Bust caches for the old league
        ctx.log(f"PoE1 league updated to: {values['poe1_league']}", tags=["config"])
    if "poe2_league" in values:
        ctx.kv.set("poe:config:poe2_league", str(values["poe2_league"]).strip())
        ctx.log(f"PoE2 league updated to: {values['poe2_league']}", tags=["config"])
    return {"ok": True}


@plugin.on_dashboard("get_class_detail")
def dash_class_detail(ctx: Context, params: dict):
    """Return skills + items for a single class.

    rpc_params: {"game": "poe1"|"poe2", "class_name": "Witch"}
    Returns table rows with type, name, usage, detail columns.
    """
    game = params.get("game", "poe2")
    class_name = params.get("class_name", "")
    if not class_name:
        return {"rows": [], "total": 0}

    league = get_league(ctx, game)
    data = api.fetch_class_builds(ctx, game, league, class_name)
    if not data:
        return {"rows": [], "total": 0}

    rows = []

    # Ascendancy row
    ascs = data.get("ascendancies", [])
    if ascs:
        rows.append({
            "type": "🌟 Ascendancy",
            "name": " / ".join(ascs),
            "usage": "",
            "detail": "",
        })

    # Skills
    for skill in data.get("skills", []):
        rows.append({
            "type": "⚡ Skill",
            "name": skill.get("name", ""),
            "usage": skill.get("usage", ""),
            "detail": skill.get("tags", ""),
        })

    # Items
    for item in data.get("top_items", []):
        rows.append({
            "type": "🎒 Unique",
            "name": item.get("name", ""),
            "usage": item.get("usage", ""),
            "detail": "",
        })

    return {"rows": rows, "total": len(rows)}


plugin.run()
