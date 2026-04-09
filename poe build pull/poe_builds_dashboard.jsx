import { useState, useEffect, useCallback } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from "recharts";

// ── Data ──────────────────────────────────────────────────────────────────────

const POE1_CLASSES = [
  { class: "Witch", count: 2400, pct: 19.8, ascendancies: "Necromancer / Elementalist / Occultist", emoji: "🧙" },
  { class: "Templar", count: 2100, pct: 17.4, ascendancies: "Inquisitor / Hierophant / Guardian", emoji: "🛡️" },
  { class: "Shadow", count: 1800, pct: 14.9, ascendancies: "Assassin / Trickster / Saboteur", emoji: "🗡️" },
  { class: "Ranger", count: 1700, pct: 14.0, ascendancies: "Deadeye / Raider / Pathfinder", emoji: "🏹" },
  { class: "Duelist", count: 1500, pct: 12.4, ascendancies: "Slayer / Gladiator / Champion", emoji: "⚔️" },
  { class: "Marauder", count: 1400, pct: 11.6, ascendancies: "Juggernaut / Berserker / Chieftain", emoji: "🔨" },
  { class: "Scion", count: 1200, pct: 9.9, ascendancies: "Ascendant / Reliquarian", emoji: "✨" },
];

const POE2_CLASSES = [
  { class: "Monk", count: 1850, pct: 16.2, ascendancies: "Invoker / Acolyte of Chayula", emoji: "👊" },
  { class: "Sorceress", count: 1720, pct: 15.1, ascendancies: "Stormweaver / Chronomancer", emoji: "🔮" },
  { class: "Warrior", count: 1580, pct: 13.8, ascendancies: "Titan / Warbringer", emoji: "⚔️" },
  { class: "Ranger", count: 1450, pct: 12.7, ascendancies: "Deadeye / Pathfinder", emoji: "🏹" },
  { class: "Mercenary", count: 1320, pct: 11.6, ascendancies: "Witchhunter / Gemling Legionnaire", emoji: "🔫" },
  { class: "Witch", count: 1180, pct: 10.3, ascendancies: "Blood Mage / Infernalist", emoji: "🧙" },
  { class: "Huntress", count: 1050, pct: 9.2, ascendancies: "Amazon / Ritualist", emoji: "🗡️" },
  { class: "Druid", count: 980, pct: 8.6, ascendancies: "Shapeshifter / Pack Leader", emoji: "🐻" },
];

const POE1_CURRENCY = [
  { name: "Mirror of Kalandra", chaos_value: 65000, volume: 50 },
  { name: "Divine Orb", chaos_value: 160, volume: 4500 },
  { name: "Awakener's Orb", chaos_value: 120, volume: 300 },
  { name: "Orb of Annulment", chaos_value: 12, volume: 800 },
  { name: "Exalted Orb", chaos_value: 8, volume: 6000 },
  { name: "Vaal Orb", chaos_value: 1.5, volume: 8000 },
  { name: "Chaos Orb", chaos_value: 1, volume: 15000 },
];

const POE2_CURRENCY = [
  { name: "Divine Orb", chaos_value: 180, volume: 1200 },
  { name: "Exalted Orb", chaos_value: 12, volume: 3500 },
  { name: "Orb of Annulment", chaos_value: 8, volume: 800 },
  { name: "Vaal Orb", chaos_value: 3, volume: 5000 },
  { name: "Chaos Orb", chaos_value: 1, volume: 10000 },
  { name: "Regal Orb", chaos_value: 0.5, volume: 4000 },
];

const TREND_DATA = [
  { day: "Mon", poe1: 42, poe2: 38 },
  { day: "Tue", poe1: 55, poe2: 47 },
  { day: "Wed", poe1: 48, poe2: 52 },
  { day: "Thu", poe1: 63, poe2: 58 },
  { day: "Fri", poe1: 71, poe2: 65 },
  { day: "Sat", poe1: 89, poe2: 78 },
  { day: "Sun", poe1: 76, poe2: 70 },
];

const PIE_DATA = [
  { name: "PoE 1", value: 444, color: "#D4A017" },
  { name: "PoE 2", value: 408, color: "#8B5CF6" },
];

// ── Components ────────────────────────────────────────────────────────────────

const StatCard = ({ title, value, icon, color }) => (
  <div style={{
    background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
    border: `1px solid ${color}33`,
    borderRadius: 12,
    padding: "20px 24px",
    position: "relative",
    overflow: "hidden",
  }}>
    <div style={{
      position: "absolute", top: -10, right: -10,
      fontSize: 64, opacity: 0.06, pointerEvents: "none",
    }}>{icon}</div>
    <div style={{ fontSize: 13, color: "#8B8A9E", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 8 }}>{title}</div>
    <div style={{ fontSize: 36, fontWeight: 700, color, fontFamily: "'Cinzel', serif", lineHeight: 1 }}>{value}</div>
  </div>
);

const ProgressBar = ({ pct, color }) => (
  <div style={{ width: "100%", height: 8, background: "rgba(255,255,255,0.05)", borderRadius: 4, overflow: "hidden" }}>
    <div style={{
      width: `${pct}%`, height: "100%", background: `linear-gradient(90deg, ${color}, ${color}88)`,
      borderRadius: 4, transition: "width 0.8s ease",
    }} />
  </div>
);

const ClassTable = ({ data, color, title }) => (
  <div style={{
    background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
    border: `1px solid ${color}22`,
    borderRadius: 12,
    padding: 24,
    overflow: "hidden",
  }}>
    <h3 style={{ margin: "0 0 16px", fontSize: 15, color, fontFamily: "'Cinzel', serif", letterSpacing: "0.04em" }}>
      📊 {title}
    </h3>
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {data.map((cls, i) => (
        <div key={cls.class} style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span style={{ fontSize: 18, width: 28, textAlign: "center" }}>{cls.emoji}</span>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
              <span style={{ fontSize: 14, fontWeight: 600, color: "#E8E6F0" }}>{cls.class}</span>
              <span style={{ fontSize: 13, color: "#8B8A9E" }}>{cls.pct}% · {cls.count.toLocaleString()}</span>
            </div>
            <ProgressBar pct={cls.pct} color={i === 0 ? color : `${color}99`} />
            <div style={{ fontSize: 11, color: "#5A586E", marginTop: 3 }}>{cls.ascendancies}</div>
          </div>
        </div>
      ))}
    </div>
  </div>
);

const CurrencyTable = ({ data, color, title }) => (
  <div style={{
    background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
    border: `1px solid ${color}22`,
    borderRadius: 12,
    padding: 24,
  }}>
    <h3 style={{ margin: "0 0 16px", fontSize: 15, color: "#FFD700", fontFamily: "'Cinzel', serif", letterSpacing: "0.04em" }}>
      💰 {title}
    </h3>
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr>
          {["Currency", "Chaos Value", "Volume"].map(h => (
            <th key={h} style={{
              textAlign: h === "Currency" ? "left" : "right",
              padding: "8px 12px", fontSize: 11, color: "#5A586E",
              borderBottom: "1px solid rgba(255,255,255,0.06)",
              textTransform: "uppercase", letterSpacing: "0.1em",
            }}>{h}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {data.map((c) => (
          <tr key={c.name} style={{ borderBottom: "1px solid rgba(255,255,255,0.03)" }}>
            <td style={{ padding: "10px 12px", fontSize: 14, color: "#E8E6F0", fontWeight: 500 }}>💎 {c.name}</td>
            <td style={{ padding: "10px 12px", fontSize: 14, color: "#FFD700", textAlign: "right", fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>
              {c.chaos_value >= 1 ? c.chaos_value.toLocaleString() : c.chaos_value}c
            </td>
            <td style={{ padding: "10px 12px", fontSize: 12, color: "#5A586E", textAlign: "right", fontFamily: "'JetBrains Mono', monospace" }}>
              {c.volume.toLocaleString()}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const ConfigPanel = ({ poe1League, poe2League, onChange, onSave }) => (
  <div style={{
    background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
    border: "1px solid rgba(0,206,209,0.15)",
    borderRadius: 12,
    padding: 24,
  }}>
    <h3 style={{ margin: "0 0 20px", fontSize: 15, color: "#00CED1", fontFamily: "'Cinzel', serif", letterSpacing: "0.04em" }}>
      ⚙️ League Configuration
    </h3>
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {[
        { label: "PoE 1 League Name", key: "poe1", value: poe1League, placeholder: "e.g. Mirage" },
        { label: "PoE 2 League Name", key: "poe2", value: poe2League, placeholder: "e.g. Fate of the Vaal" },
      ].map(f => (
        <div key={f.key}>
          <label style={{ display: "block", fontSize: 12, color: "#8B8A9E", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.08em" }}>
            {f.label}
          </label>
          <input
            type="text"
            value={f.value}
            placeholder={f.placeholder}
            onChange={e => onChange(f.key, e.target.value)}
            style={{
              width: "100%", padding: "10px 14px", fontSize: 14,
              background: "rgba(0,0,0,0.3)", border: "1px solid rgba(255,255,255,0.08)",
              borderRadius: 8, color: "#E8E6F0", outline: "none",
              fontFamily: "'JetBrains Mono', monospace",
              boxSizing: "border-box",
              transition: "border-color 0.2s",
            }}
            onFocus={e => e.target.style.borderColor = "#00CED155"}
            onBlur={e => e.target.style.borderColor = "rgba(255,255,255,0.08)"}
          />
        </div>
      ))}
      <button
        onClick={onSave}
        style={{
          padding: "10px 24px", fontSize: 14, fontWeight: 600,
          background: "linear-gradient(135deg, #00CED1 0%, #0088AA 100%)",
          border: "none", borderRadius: 8, color: "#0A0812",
          cursor: "pointer", fontFamily: "'Cinzel', serif",
          letterSpacing: "0.06em", alignSelf: "flex-start",
          transition: "transform 0.15s, box-shadow 0.15s",
        }}
        onMouseDown={e => e.target.style.transform = "scale(0.97)"}
        onMouseUp={e => e.target.style.transform = "scale(1)"}
      >
        Save Configuration
      </button>
    </div>
  </div>
);

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "rgba(20,16,28,0.96)", border: "1px solid rgba(255,255,255,0.1)",
      borderRadius: 8, padding: "10px 14px", fontSize: 13,
    }}>
      <div style={{ color: "#8B8A9E", marginBottom: 6, fontWeight: 600 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color, display: "flex", gap: 8, alignItems: "center" }}>
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: p.color, display: "inline-block" }} />
          {p.name}: {p.value}
        </div>
      ))}
    </div>
  );
};

// ── Main ──────────────────────────────────────────────────────────────────────

export default function PoEDashboard() {
  const [activeTab, setActiveTab] = useState("overview");
  const [poe1League, setPoe1League] = useState("Mirage");
  const [poe2League, setPoe2League] = useState("Fate of the Vaal");
  const [saved, setSaved] = useState(false);

  const totalLookups = TREND_DATA.reduce((s, d) => s + d.poe1 + d.poe2, 0);
  const poe1Total = TREND_DATA.reduce((s, d) => s + d.poe1, 0);
  const poe2Total = TREND_DATA.reduce((s, d) => s + d.poe2, 0);

  const handleConfigChange = useCallback((key, val) => {
    if (key === "poe1") setPoe1League(val);
    else setPoe2League(val);
    setSaved(false);
  }, []);

  const handleSave = useCallback(() => setSaved(true), []);

  const tabs = [
    { id: "overview", label: "Overview", icon: "📊" },
    { id: "poe1", label: "PoE 1", icon: "🔨" },
    { id: "poe2", label: "PoE 2", icon: "🔮" },
    { id: "config", label: "Settings", icon: "⚙️" },
  ];

  return (
    <div style={{
      minHeight: "100vh",
      background: "radial-gradient(ellipse at 20% 0%, rgba(100,50,180,0.08) 0%, transparent 50%), radial-gradient(ellipse at 80% 100%, rgba(0,206,209,0.05) 0%, transparent 50%), #0A0812",
      color: "#E8E6F0",
      fontFamily: "'Crimson Pro', 'Georgia', serif",
      padding: 0,
    }}>
      <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=Crimson+Pro:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />

      {/* Header */}
      <div style={{
        padding: "28px 32px 20px",
        borderBottom: "1px solid rgba(255,255,255,0.06)",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        flexWrap: "wrap", gap: 16,
      }}>
        <div>
          <h1 style={{
            margin: 0, fontSize: 24, fontFamily: "'Cinzel', serif", fontWeight: 700,
            background: "linear-gradient(135deg, #D4A017, #FFD700)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent",
            letterSpacing: "0.04em",
          }}>
            ⚡ PoE Builds Dashboard
          </h1>
          <p style={{ margin: "4px 0 0", fontSize: 13, color: "#5A586E" }}>
            Path of Exile 1 & 2 — build lookups, class meta, currency prices
          </p>
        </div>
        <div style={{ display: "flex", gap: 4, background: "rgba(255,255,255,0.03)", borderRadius: 10, padding: 3 }}>
          {tabs.map(t => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              style={{
                padding: "8px 16px", fontSize: 13, fontWeight: 600,
                background: activeTab === t.id ? "rgba(212,160,23,0.15)" : "transparent",
                border: activeTab === t.id ? "1px solid rgba(212,160,23,0.3)" : "1px solid transparent",
                borderRadius: 8, color: activeTab === t.id ? "#FFD700" : "#5A586E",
                cursor: "pointer", fontFamily: "'Crimson Pro', serif",
                transition: "all 0.2s",
              }}
            >
              {t.icon} {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div style={{ padding: "24px 32px 40px", maxWidth: 1200, margin: "0 auto" }}>

        {/* ── Overview Tab ── */}
        {activeTab === "overview" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            {/* Stat cards */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16 }}>
              <StatCard title="Total Lookups (7d)" value={totalLookups} icon="⚡" color="#FFD700" />
              <StatCard title="PoE 1 Lookups" value={poe1Total} icon="🔨" color="#D4A017" />
              <StatCard title="PoE 2 Lookups" value={poe2Total} icon="🔮" color="#8B5CF6" />
            </div>

            {/* Charts row */}
            <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 16 }}>
              {/* Trend chart */}
              <div style={{
                background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
                border: "1px solid rgba(255,255,255,0.06)",
                borderRadius: 12, padding: 24,
              }}>
                <h3 style={{ margin: "0 0 16px", fontSize: 15, color: "#E8E6F0", fontFamily: "'Cinzel', serif" }}>
                  📈 Lookup Trend (7d)
                </h3>
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={TREND_DATA}>
                    <XAxis dataKey="day" stroke="#3A384E" tick={{ fill: "#5A586E", fontSize: 12 }} />
                    <YAxis stroke="#3A384E" tick={{ fill: "#5A586E", fontSize: 12 }} />
                    <Tooltip content={<CustomTooltip />} />
                    <Line type="monotone" dataKey="poe1" name="PoE 1" stroke="#D4A017" strokeWidth={2.5} dot={{ r: 4, fill: "#D4A017" }} />
                    <Line type="monotone" dataKey="poe2" name="PoE 2" stroke="#8B5CF6" strokeWidth={2.5} dot={{ r: 4, fill: "#8B5CF6" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Pie chart */}
              <div style={{
                background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
                border: "1px solid rgba(255,255,255,0.06)",
                borderRadius: 12, padding: 24,
                display: "flex", flexDirection: "column", alignItems: "center",
              }}>
                <h3 style={{ margin: "0 0 8px", fontSize: 15, color: "#E8E6F0", fontFamily: "'Cinzel', serif", alignSelf: "flex-start" }}>
                  🎮 By Game
                </h3>
                <ResponsiveContainer width="100%" height={180}>
                  <PieChart>
                    <Pie data={PIE_DATA} cx="50%" cy="50%" innerRadius={45} outerRadius={70} paddingAngle={4} dataKey="value">
                      {PIE_DATA.map((entry, i) => <Cell key={i} fill={entry.color} stroke="none" />)}
                    </Pie>
                    <Tooltip content={<CustomTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                <div style={{ display: "flex", gap: 20, marginTop: 4 }}>
                  {PIE_DATA.map(p => (
                    <div key={p.name} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: "#8B8A9E" }}>
                      <span style={{ width: 10, height: 10, borderRadius: "50%", background: p.color }} />
                      {p.name}: {p.value}
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* League info */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
              <div style={{
                background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
                border: "1px solid rgba(212,160,23,0.15)",
                borderRadius: 12, padding: 24,
              }}>
                <h3 style={{ margin: "0 0 8px", fontSize: 16, color: "#D4A017", fontFamily: "'Cinzel', serif" }}>🔨 PoE 1 — Mirage (3.28)</h3>
                <p style={{ color: "#8B8A9E", fontSize: 14, lineHeight: 1.6, margin: 0 }}>
                  Djinn encounters, Wishes, Atlas rework with Astrolabes. New Reliquarian Scion ascendancy.
                  <span style={{ display: "block", marginTop: 8, color: "#5A586E", fontSize: 12 }}>March 6 → ~July 13, 2026 · 7 classes, 20 ascendancies</span>
                </p>
              </div>
              <div style={{
                background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
                border: "1px solid rgba(139,92,246,0.15)",
                borderRadius: 12, padding: 24,
              }}>
                <h3 style={{ margin: "0 0 8px", fontSize: 16, color: "#8B5CF6", fontFamily: "'Cinzel', serif" }}>🔮 PoE 2 — Fate of the Vaal (0.4.0)</h3>
                <p style={{ color: "#8B8A9E", fontSize: 14, lineHeight: 1.6, margin: 0 }}>
                  Vaal temple dungeons, Atziri encounters, Druid class. Next: 0.5.0 with endgame rework.
                  <span style={{ display: "block", marginTop: 8, color: "#5A586E", fontSize: 12 }}>Dec 12, 2025 → ~May 2026 · 8 classes, 16 ascendancies</span>
                </p>
              </div>
            </div>
          </div>
        )}

        {/* ── PoE 1 Tab ── */}
        {activeTab === "poe1" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
              <ClassTable data={POE1_CLASSES} color="#D4A017" title="Class Distribution — Mirage" />
              <CurrencyTable data={POE1_CURRENCY} color="#D4A017" title="Currency Prices — Mirage" />
            </div>
            <div style={{
              background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
              border: "1px solid rgba(212,160,23,0.12)", borderRadius: 12, padding: 24,
            }}>
              <h3 style={{ margin: "0 0 16px", fontSize: 15, color: "#D4A017", fontFamily: "'Cinzel', serif" }}>📊 Class Popularity</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={POE1_CLASSES} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" stroke="#3A384E" tick={{ fill: "#5A586E", fontSize: 12 }} />
                  <YAxis dataKey="class" type="category" stroke="#3A384E" tick={{ fill: "#8B8A9E", fontSize: 13 }} width={80} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="count" name="Characters" fill="#D4A017" radius={[0, 6, 6, 0]} barSize={18} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* ── PoE 2 Tab ── */}
        {activeTab === "poe2" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
              <ClassTable data={POE2_CLASSES} color="#8B5CF6" title="Class Distribution — Fate of the Vaal" />
              <CurrencyTable data={POE2_CURRENCY} color="#8B5CF6" title="Currency Prices — Fate of the Vaal" />
            </div>
            <div style={{
              background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
              border: "1px solid rgba(139,92,246,0.12)", borderRadius: 12, padding: 24,
            }}>
              <h3 style={{ margin: "0 0 16px", fontSize: 15, color: "#8B5CF6", fontFamily: "'Cinzel', serif" }}>📊 Class Popularity</h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={POE2_CLASSES} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" stroke="#3A384E" tick={{ fill: "#5A586E", fontSize: 12 }} />
                  <YAxis dataKey="class" type="category" stroke="#3A384E" tick={{ fill: "#8B8A9E", fontSize: 13 }} width={80} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="count" name="Characters" fill="#8B5CF6" radius={[0, 6, 6, 0]} barSize={18} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* ── Config Tab ── */}
        {activeTab === "config" && (
          <div style={{ maxWidth: 520, display: "flex", flexDirection: "column", gap: 16 }}>
            <ConfigPanel
              poe1League={poe1League}
              poe2League={poe2League}
              onChange={handleConfigChange}
              onSave={handleSave}
            />
            {saved && (
              <div style={{
                padding: "12px 16px", fontSize: 14,
                background: "rgba(0,206,209,0.08)", border: "1px solid rgba(0,206,209,0.2)",
                borderRadius: 8, color: "#00CED1",
              }}>
                ✓ Configuration saved. Cache will refresh on next lookup.
              </div>
            )}
            <div style={{
              padding: 20,
              background: "linear-gradient(135deg, rgba(20,16,28,0.95) 0%, rgba(30,24,42,0.9) 100%)",
              border: "1px solid rgba(255,255,255,0.04)", borderRadius: 12,
              fontSize: 13, color: "#5A586E", lineHeight: 1.7,
            }}>
              <strong style={{ color: "#8B8A9E" }}>How league config works:</strong>
              <br />
              When a new league launches, update the name here. The plugin will clear its cache and start pulling fresh data for the new league. No redeployment needed.
              <br /><br />
              <strong style={{ color: "#8B8A9E" }}>Data sources:</strong>
              <br />
              PoE 1 uses the documented poe.ninja API. PoE 2 uses undocumented endpoints discovered via network interception. Both fall back to GGG's official ladder API, then to curated meta data if APIs are unreachable.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
