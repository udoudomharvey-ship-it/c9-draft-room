"use client";
import { ReactNode, useEffect, useState } from "react";
import { Analysis, Callout, Champ, ForecastPlayer, Player, Scout, analyze, getChamps, getFearlessForecast, getHowToWin, getScout, getTeams } from "../lib/api";
import { DraftState, PHASES, Side, currentStep, isDraftComplete, isSeriesOver, unavailable, viablePool, winsNeeded } from "../lib/draft";
import { useDraft } from "../lib/store";

const DD = "https://ddragon.leagueoflegends.com/cdn";
const FALLBACK_VER = "15.1.1";
const ROLES = ["All", "Top", "Jungle", "Mid", "ADC", "Support"];
const S = {
  blue: { text: "text-c9", bg: "bg-c9", ring: "ring-c9", grad: "bg-gradient-to-r" },
  red: { text: "text-rose", bg: "bg-rose", ring: "ring-rose", grad: "bg-gradient-to-l" },
} as const;

function Icon({ id, ver, size = 40, cls = "" }: { id: string; ver: string; size?: number; cls?: string }) {
  const [bad, setBad] = useState(false);
  return bad
    ? <span className={`inline-grid place-items-center rounded bg-panel text-[9px] ${cls}`} style={{ width: size, height: size }}>{id.slice(0, 4)}</span>
    : <img alt={id} width={size} height={size} onError={() => setBad(true)} className={`rounded ${cls}`} src={`${DD}/${ver}/img/champion/${id}.png`} />;
}

function PickSlot({ id, side, idx, active }: { id?: string; side: Side; idx: number; active: boolean }) {
  const [bad, setBad] = useState(false);
  const s = S[side];
  return (
    <div className={`relative h-[74px] overflow-hidden rounded-md bg-panel ${active ? `ring-2 ${s.ring} animate-pulse` : "ring-1 ring-white/10"}`}>
      {id ? <>
        {!bad && <img key={id} alt="" onError={() => setBad(true)} src={`${DD}/img/champion/splash/${id}_0.jpg`} className="absolute inset-0 h-full w-full object-cover object-[50%_18%] lock-in" />}
        <div className={`absolute inset-0 ${s.grad} from-ink/90 via-ink/20 to-transparent`} />
        <span className={`absolute bottom-1 font-display text-xl leading-none ${side === "blue" ? "left-3" : "right-3"}`}>{id}</span>
      </> : <span className="absolute inset-0 grid place-items-center text-sm text-white/30">{active ? "Choosing…" : `Pick ${idx + 1}`}</span>}
    </div>
  );
}

function Panel({ title, children, note }: { title: string; children: ReactNode; note?: string }) {
  return (
    <section className="rounded-xl border border-white/10 bg-panel/70 p-4 backdrop-blur">
      <h2 className="font-display text-2xl leading-none">{title}</h2>
      {note && <p className="mb-3 mt-1 text-xs text-white/50">{note}</p>}
      <div className={note ? "" : "mt-3"}>{children}</div>
    </section>
  );
}

function DamageBar({ a }: { a: Analysis | null }) {
  const p = a?.profile ?? { ad: 0, ap: 0, true: 0, engage: 0, scaling: 0 };
  const t = p.ad + p.ap + p.true || 1;
  return (
    <div className="mt-3">
      <div className="flex h-2 overflow-hidden rounded-full bg-white/10">
        <div style={{ width: `${(p.ad / t) * 100}%` }} className="bg-[#F2994A]" />
        <div style={{ width: `${(p.ap / t) * 100}%` }} className="bg-[#8C7BFF]" />
        <div style={{ width: `${(p.true / t) * 100}%` }} className="bg-white" />
      </div>
      <p className="mt-1 text-xs text-white/60">Physical {Math.round(p.ad)} · Magic {Math.round(p.ap)} · True {Math.round(p.true)}</p>
      <p className="text-xs text-white/60">Engage {p.engage}/10 · Late-game scaling {p.scaling}/10</p>
      {a?.warnings.map((w) => <p key={w} className="mt-1 text-xs text-gold">{w}</p>)}
    </div>
  );
}


const RING = [78, 108, 138, 168, 198];
const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 997, 7);
const pt = (r: number, deg: number): [number, number] => [r * Math.cos((deg * Math.PI) / 180), r * Math.sin((deg * Math.PI) / 180)];
const arc = (r: number, a0: number, a1: number) => { const [x0, y0] = pt(r, a0), [x1, y1] = pt(r, a1); return `M${x0} ${y0}A${r} ${r} 0 0 1 ${x1} ${y1}`; };

/** The opponent's champion pools as living orbits. Fearless locks pull planets into the vault at the centre. */
const topPool = (p: Player) => p.pool.slice(0, 8);
type Hov = { role: string; champion: string; games: number; win_rate: number; kda: number };
function Orrery({ scout, draft, ver, onPick }: { scout: Scout; draft: DraftState; ver: string; onPick: (c: string) => void }) {
  const [hov, setHov] = useState<Hov | null>(null);
  const step = currentStep(draft), used = unavailable(draft), over = isSeriesOver(draft);
  const total = scout.pools.reduce((a, p) => a + topPool(p).reduce((b, c) => b + c.games, 0), 0) || 1;
  const left = scout.pools.reduce((a, p) => a + topPool(p).filter((c) => !draft.locked.includes(c.champion)).reduce((b, c) => b + c.games, 0), 0);
  const pct = Math.round((left / total) * 100);
  const tone = pct > 60 ? "#E3B964" : pct > 30 ? "#F2994A" : "#F0506E";
  return (
    <figure>
      <svg viewBox="-250 -250 500 500" className="mx-auto w-full max-w-[620px]" role="group" aria-label="Opponent champion pools drawn as orbits">
        <defs><radialGradient id="glow"><stop offset="0" stopColor="#1BA7E8" stopOpacity=".2" /><stop offset="1" stopColor="#1BA7E8" stopOpacity="0" /></radialGradient></defs>
        <circle r="250" fill="url(#glow)" />
        {PHASES.map((p, i) => {
          const a0 = -90 + i * 18 + 1, cur = i === draft.step, col = p.side === "blue" ? "#1BA7E8" : "#F0506E";
          return <path key={i} d={arc(236, a0, a0 + 16)} fill="none" strokeLinecap="round" strokeWidth={p.type === "pick" ? 9 : 4}
            stroke={cur ? "#E3B964" : col} opacity={cur ? 1 : i < draft.step ? 0.95 : 0.22} className={cur ? "animate-pulse" : ""}><title>{`${p.side} ${p.type}`}</title></path>;
        })}
        {RING.map((r, i) => <circle key={r} r={r} fill="none" stroke="rgba(255,255,255,.1)" strokeDasharray={i % 2 ? "1 5" : undefined} />)}
        {draft.locked.length > 0 && <circle key={draft.locked.length} r="46" fill="none" stroke="#E3B964" strokeWidth="3" className="shock" />}
        <circle r="46" fill="rgba(0,0,0,.35)" stroke={tone} strokeDasharray="2 4" className={pct <= 30 ? "animate-pulse" : ""} />
        {hov ? <>
          <text y="-4" textAnchor="middle" className="font-display" fontSize="14" fill="#fff">{hov.champion}</text>
          <text y="8" textAnchor="middle" fontSize="7" fill="rgba(255,255,255,.7)">{hov.games} games · {hov.win_rate}% wins</text>
          <text y="18" textAnchor="middle" fontSize="7" fill="rgba(255,255,255,.7)">{hov.kda} KDA · {hov.role}</text>
        </> : <>
          <text y="5" textAnchor="middle" className="font-display" fontSize="26" fill={tone}>{pct}%</text>
          <text y="18" textAnchor="middle" fontSize="7" fill="rgba(255,255,255,.6)">{pct <= 30 ? "pool critical" : `of ${scout.team}’s pool left`}</text>
        </>}
        {scout.pools.map((pl, i) => {
          const dur = 110 + i * 35, fwd = i % 2 === 0;
          return (
            <g key={pl.player} className="ring" style={{ animation: `${fwd ? "orbit" : "counter"} ${dur}s linear infinite` }}>
              {topPool(pl).map((c, k) => {
                const locked = draft.locked.includes(c.champion), off = used.has(c.champion);
                const rad = locked ? 6 : Math.min(8 + c.games * 0.45, 17);
                const [x, y] = locked ? pt(39, hash(c.champion) % 360) : pt(RING[i], 20 + i * 37 + (k * 360) / topPool(pl).length);
                const id = `pl-${i}-${k}`, can = !off && !over && !!step;
                return (
                  <g key={`${pl.player}-${c.champion}`} onClick={() => can && onPick(c.champion)} opacity={off && !locked ? 0.4 : 1}
                    onMouseEnter={() => setHov({ role: pl.role, champion: c.champion, games: c.games, win_rate: c.win_rate, kda: c.kda })} onMouseLeave={() => setHov(null)}
                    className={can ? "cursor-pointer" : ""} style={{ transform: `translate(${x}px, ${y}px)`, transition: locked ? "transform 1.6s cubic-bezier(.5,0,.1,1)" : "none" }}>
                    <g className="planet" style={{ animation: `${fwd ? "counter" : "orbit"} ${dur}s linear infinite` }}>
                      <clipPath id={id}><circle r={rad} /></clipPath>
                      <circle r={rad + 2} fill="#0B1322" stroke={locked ? "#E3B964" : c.win_rate >= 55 ? "#1BA7E8" : c.win_rate < 45 ? "#F0506E" : "rgba(255,255,255,.35)"} strokeWidth="2" />
                      <image href={`${DD}/${ver}/img/champion/${c.champion}.png`} x={-rad} y={-rad} width={rad * 2} height={rad * 2} clipPath={`url(#${id})`} style={locked ? { filter: "grayscale(1)" } : undefined} />
                    </g>
                  </g>);
              })}
            </g>);
        })}
      </svg>
      <figcaption className="mx-auto max-w-md text-center text-xs text-white/50">
        Each ring is one {scout.team} player, inner to outer: Top to Support. Planet size is games played; the outline shows win rate. Hover for stats, click to pick or ban. Locked champions fall into the vault.
      </figcaption>
    </figure>
  );
}

export default function Page() {
  const { draft, error, act, autoFill, finish, reset } = useDraft();
  const [ver, setVer] = useState(FALLBACK_VER);
  const [demo, setDemo] = useState(false);
  const [champs, setChamps] = useState<Champ[]>([]);
  const [teams, setTeams] = useState<string[]>([]);
  const [opp, setOpp] = useState("");
  const [scout, setScout] = useState<Scout | null>(null);
  const [callouts, setCallouts] = useState<Callout[]>([]);
  const [forecast, setForecast] = useState<ForecastPlayer[] | null>(null);
  const [forecastError, setForecastError] = useState<string | null>(null);
  const [ana, setAna] = useState<Record<Side, Analysis | null>>({ blue: null, red: null });
  const [role, setRole] = useState("All");
  const [q, setQ] = useState("");
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);

  const downloadReport = async () => {
    if (!opp) return;
    setReportLoading(true);
    setReportError(null);
    try {
      const response = await fetch(`/api/report/${encodeURIComponent(opp)}`);
      if (!response.ok) throw new Error(`Report download failed (${response.status}).`);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `scouting-report-${opp}.md`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      setReportError(e instanceof Error ? e.message : "Unable to download report.");
    } finally {
      setReportLoading(false);
    }
  };

  useEffect(() => {
    setDemo(new URLSearchParams(window.location.search).get("demo") === "1");
  }, []);
  useEffect(() => {
    fetch("https://ddragon.leagueoflegends.com/api/versions.json").then((r) => r.json()).then((v: string[]) => setVer(v[0])).catch(() => {});
    Promise.all([getChamps(), getTeams()]).then(([c, t]) => { const o = t.filter((x) => x !== "C9" && !x.includes("Cloud9")); setChamps(c); setTeams(o); setOpp((cur) => (o.includes(cur) ? cur : o[0] ?? "")); }).catch((e: Error) => setLoadErr(e.message));
  }, []);
  useEffect(() => {
    if (!opp) return;
    let cancelled = false;
    getScout(opp).then((result) => { if (!cancelled) setScout(result); })
      .catch((e: Error) => { if (!cancelled) setLoadErr(e.message); });
    return () => { cancelled = true; };
  }, [opp]);
  useEffect(() => {
    if (!opp) return;
    let cancelled = false;
    getHowToWin(opp, draft.locked).then((result) => { if (!cancelled) setCallouts(result); })
      .catch(() => { if (!cancelled) setCallouts([]); });
    return () => { cancelled = true; };
  }, [opp, draft.locked]);
  useEffect(() => {
    if (!opp) return;
    let cancelled = false;
    setForecast(null);
    setForecastError(null);
    getFearlessForecast(opp, draft.locked)
      .then((result) => { if (!cancelled) setForecast(result); })
      .catch((e: Error) => { if (!cancelled) { setForecast([]); setForecastError(e.message); } });
    return () => { cancelled = true; };
  }, [opp, draft.locked]);
  useEffect(() => {
    let cancelled = false;
    Promise.all([analyze(draft.picks.blue, draft.picks.red), analyze(draft.picks.red, draft.picks.blue)])
      .then(([b, r]) => { if (!cancelled) setAna({ blue: b, red: r }); }).catch(() => {});
    return () => { cancelled = true; };
  }, [draft.picks]);

  if (loadErr) return <main className="p-8 text-rose">The API isn’t reachable ({loadErr}). Start the backend on port 8000, then reload.</main>;

  const step = currentStep(draft);
  const used = unavailable(draft);
  const oppSide: Side = draft.blueTeam === "B" ? "blue" : "red";
  const name = (s: Side) => (s === oppSide ? opp : "C9");
  const bluePct = ana.blue?.predicted_win_rate ?? 50;
  const shown = champs.filter((c) => (role === "All" || c.role === role) && c.id.toLowerCase().includes(q.toLowerCase()));
  const over = isSeriesOver(draft);
  const catalog = champs.map((champ) => champ.id);
  const prefer = scout?.pools.map((player) => player.pool.slice().sort((a, b) => b.games - a.games)[0]?.champion)
    .filter((champion): champion is string => champion !== undefined) ?? [];

  const column = (side: Side) => (
    <div className={side === "red" ? "lg:text-right" : ""}>
      <div className={`flex items-baseline gap-2 ${side === "red" ? "lg:flex-row-reverse" : ""}`}>
        <h2 className={`font-display text-4xl leading-none ${S[side].text}`}>{name(side)}</h2>
        <span className="text-xs text-white/50">{side} side</span>
      </div>
      <div className="mt-3 space-y-1.5">
        {[0, 1, 2, 3, 4].map((i) => <PickSlot key={i} side={side} idx={i} id={draft.picks[side][i]} active={!!step && step.type === "pick" && step.side === side && draft.picks[side].length === i} />)}
      </div>
      <div className={`mt-2 flex gap-1 ${side === "red" ? "lg:justify-end" : ""}`}>
        {[0, 1, 2, 3, 4].map((i) => {
          const b = draft.bans[side][i];
          return <div key={i} className={`relative grid h-8 w-8 place-items-center overflow-hidden rounded bg-ink ring-1 ${step?.type === "ban" && step.side === side && draft.bans[side].length === i ? `${S[side].ring} ring-2 animate-pulse` : "ring-white/10"}`}>
            {b && <><Icon id={b} ver={ver} size={32} cls="grayscale opacity-60" /><span className="absolute h-px w-11 rotate-45 bg-white/70" /></>}
          </div>;
        })}
      </div>
      <DamageBar a={ana[side]} />
    </div>
  );

  return (
    <main className="mx-auto max-w-[1500px] px-4 pb-16 pt-5 lg:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl leading-none">Draft room</h1>
          <p className="mt-1 text-sm text-white/60">Cloud9 scouting and Fearless draft, game {Math.min(draft.gameNo, draft.format === "Bo3" ? 3 : 5)} of {draft.format === "Bo3" ? 3 : 5}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <label className="flex items-center gap-2">Opponent
            <select className="rounded-md border border-white/15 bg-panel px-2 py-1" value={opp} onChange={(e) => setOpp(e.target.value)}>{teams.map((t) => <option key={t}>{t}</option>)}</select></label>
          <label className="flex items-center gap-2">Series
            <select className="rounded-md border border-white/15 bg-panel px-2 py-1" value={draft.format} onChange={(e) => reset(e.target.value as "Bo3" | "Bo5")}><option>Bo3</option><option>Bo5</option></select></label>
          <div className="flex items-center gap-2 rounded-md border border-white/15 bg-panel px-3 py-1">
            <span className="text-c9">C9</span>
            {Array.from({ length: winsNeeded(draft.format) }, (_, i) => <span key={i} className={`h-2.5 w-2.5 rounded-full ${i < draft.wins.A ? "bg-c9" : "bg-white/15"}`} />)}
            <span className="px-1 text-white/40">vs</span>
            {Array.from({ length: winsNeeded(draft.format) }, (_, i) => <span key={i} className={`h-2.5 w-2.5 rounded-full ${i < draft.wins.B ? "bg-rose" : "bg-white/15"}`} />)}
            <span className="text-rose">{opp}</span>
          </div>
          <button className="rounded-md border border-white/15 px-3 py-1 hover:bg-white/10" onClick={() => reset()}>Restart series</button>
          {demo && !isDraftComplete(draft) && !over && <button className="rounded-md border border-white/15 px-3 py-1 text-white/70 hover:bg-white/10" onClick={() => autoFill(catalog, prefer)}>Auto-fill draft (demo)</button>}
          <button className="rounded-md border border-white/15 px-3 py-1 hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50" onClick={downloadReport} disabled={reportLoading || !opp}>
            {reportLoading ? "Preparing report…" : "Download report"}
          </button>
        </div>
      </header>

      {error && <p role="alert" className="mt-4 rounded-md border border-rose/40 bg-rose/15 px-3 py-2 text-sm">{error}</p>}
      {reportError && <p role="alert" className="mt-4 rounded-md border border-rose/40 bg-rose/15 px-3 py-2 text-sm">{reportError}</p>}

      <div className={`mt-6 grid gap-6 ${over ? "" : "lg:grid-cols-[290px_1fr_290px]"}`}>
        {!over && column("blue")}

        <div className={`min-w-0 ${over ? "mx-auto w-full max-w-5xl" : ""}`}>
          {scout && <Orrery scout={scout} draft={draft} ver={ver} onPick={act} />}
          {!over ? <>
            <p className="mt-2 text-center font-display text-3xl">
              {step ? <><span className={S[step.side].text}>{name(step.side)}</span> {step.type === "ban" ? "bans" : "picks"}</> : "Draft locked in. Who won?"}
            </p>
            <div className="mx-auto mt-2 max-w-md">
              <div className="flex h-3 overflow-hidden rounded-full bg-rose"><div className="bg-c9 transition-all duration-500" style={{ width: `${bluePct}%` }} /></div>
              <p className="mt-1 text-center text-xs text-white/60">Draft edge: blue {bluePct}% / red {Math.round((100 - bluePct) * 10) / 10}% (estimate from champion data)</p>
            </div>

            {isDraftComplete(draft) && (
              <div className="mt-4 flex justify-center gap-3">
                <button onClick={() => finish("blue")} className="rounded-md bg-c9 px-5 py-2 font-display text-xl text-ink">{name("blue")} won</button>
                <button onClick={() => finish("red")} className="rounded-md bg-rose px-5 py-2 font-display text-xl text-ink">{name("red")} won</button>
              </div>)}

            {draft.locked.length > 0 && (
              <div className="mt-4 rounded-lg border border-gold/40 bg-gold/10 p-3">
                <p className="mb-2 text-sm text-gold">Fearless vault: {draft.locked.length} champions can’t be picked again this series</p>
                <div className="flex flex-wrap gap-1">{draft.locked.map((c) => <Icon key={c} id={c} ver={ver} size={30} cls="ring-1 ring-gold/60 grayscale" />)}</div>
              </div>)}

            <div className="mt-4 flex flex-wrap items-center gap-2">
              {ROLES.map((r) => <button key={r} onClick={() => setRole(r)} className={`rounded-full px-3 py-1 text-sm ${role === r ? "bg-white text-ink" : "bg-white/10 hover:bg-white/20"}`}>{r}</button>)}
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search champions" className="ml-auto w-40 rounded-md border border-white/15 bg-panel px-2 py-1 text-sm" />
            </div>
            <div className="mt-3 grid grid-cols-[repeat(auto-fill,minmax(56px,1fr))] gap-2">
              {shown.map((c) => {
                const locked = draft.locked.includes(c.id), off = used.has(c.id);
                return (
                  <button key={c.id} disabled={off} onClick={() => act(c.id)} title={`${c.id} · ${c.role}${locked ? " · locked by Fearless" : ""}`}
                    className={`relative overflow-hidden rounded-md ring-1 transition ${locked ? "ring-gold/50" : "ring-white/10"} ${off ? "opacity-30 grayscale" : "hover:-translate-y-0.5 hover:ring-2 hover:ring-white"}`}>
                    <Icon id={c.id} ver={ver} size={56} cls="w-full h-auto" />
                    {locked && <span className="absolute inset-0 grid place-items-center bg-ink/60 text-gold text-lg">🔒</span>}
                  </button>);
              })}
              {shown.length === 0 && <p className="col-span-full text-sm text-white/50">No champions match. Clear the search or pick another role.</p>}
            </div>
          </> : <section className="mt-6 rounded-xl border border-gold/40 bg-panel/80 p-5 shadow-lg shadow-black/20 sm:p-7">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-5">
              <div>
                <p className="text-sm font-semibold uppercase tracking-widest text-gold">Series complete</p>
                <h2 className="mt-1 font-display text-3xl">Final score</h2>
              </div>
              <p className="flex items-center gap-3 font-display text-3xl sm:text-4xl">
                <span className="text-c9">C9</span><span>{draft.wins.A}–{draft.wins.B}</span><span className="text-rose">{opp}</span>
              </p>
            </div>
            <div className="mt-5 space-y-4">
              {draft.history.map((game) => {
                const blueTeam = game.blueTeam === "A" ? "C9" : opp;
                const redTeam = game.blueTeam === "A" ? opp : "C9";
                const winner = game.winner === "A" ? "C9" : opp;
                return (
                  <article key={game.gameNo} className="rounded-lg border border-white/10 bg-ink/50 p-4">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="font-display text-2xl">Game {game.gameNo}</h3>
                      <p className={`text-sm font-semibold ${game.winner === game.blueTeam ? "text-c9" : "text-rose"}`}>Winner: {winner}</p>
                    </div>
                    <div className="mt-3 grid gap-4 md:grid-cols-2">
                      {(["blue", "red"] as Side[]).map((side) => {
                        const team = side === "blue" ? blueTeam : redTeam;
                        return (
                          <section key={side} className="rounded-md bg-panel/70 p-3">
                            <h4 className={`font-display text-xl ${S[side].text}`}>{team}<span className="ml-2 font-sans text-xs font-normal text-white/50">{side} side</span></h4>
                            <div className="mt-3">
                              <p className="mb-1 text-xs uppercase tracking-wide text-white/50">Picks</p>
                              <div className="flex flex-wrap gap-2">
                                {game.picks[side].map((champion) => <div key={champion} className="flex items-center gap-1.5 rounded bg-ink/60 pr-2 text-sm"><Icon id={champion} ver={ver} size={36} /><span>{champion}</span></div>)}
                              </div>
                            </div>
                            <div className="mt-3">
                              <p className="mb-1 text-xs uppercase tracking-wide text-white/50">Bans</p>
                              <div className="flex flex-wrap gap-2">
                                {game.bans[side].map((champion) => <div key={champion} className="flex items-center gap-1.5 rounded bg-ink/60 pr-2 text-sm"><Icon id={champion} ver={ver} size={36} cls="grayscale opacity-60" /><span>{champion}</span></div>)}
                              </div>
                            </div>
                          </section>);
                      })}
                    </div>
                  </article>);
              })}
            </div>
            <button onClick={() => reset()} className="mt-6 w-full rounded-md bg-gold px-6 py-3 font-display text-2xl text-ink transition hover:brightness-110 sm:w-auto">Start new series</button>
          </section>}
        </div>

        {!over && column("red")}
      </div>

      <div className="mt-8 grid gap-4 lg:grid-cols-4">
        <Panel title="How to win" note={`Counter-strategy as ${opp}’s pools shrink`}>
          {callouts.length === 0 ? <div>
              <p className="mb-2 text-sm text-white/50">No locks yet, so deny comfort picks now. After game 1, locks start squeezing their pools.</p>
              {scout?.pools.map((pl) => { const t = pl.pool[0]; return t ? <p key={pl.player} className="mb-1 border-l-2 border-white/30 pl-3 text-sm text-white/80">Deny {pl.role} {t.champion}: {t.games} games, {Math.round(t.win_rate)}% wins.</p> : null; })}
            </div> :
            <ul className="space-y-2">{callouts.map((c, i) => (
              <li key={i} className={`border-l-2 pl-3 text-sm ${c.severity === "critical" ? "border-rose text-rose" : c.severity === "warning" ? "border-gold text-gold" : "border-white/30 text-white/80"}`}>{c.message}</li>))}</ul>}
        </Panel>

        <Panel title="Fearless forecast" note="Top-eight champion games still available">
          {forecastError ? <p className="text-sm text-rose">Forecast unavailable: {forecastError}</p> : forecast === null ? <p className="text-sm text-white/50">Loading forecast…</p> : (
            <div className="space-y-3">
              {forecast.map((player) => {
                const color = player.risk === "critical" ? "bg-rose" : player.risk === "high" ? "bg-gold" : player.risk === "medium" ? "bg-[#F2994A]" : "bg-c9";
                return (
                  <div key={player.player} title={player.champions.map((champ) => champ.champion).join(", ")}>
                    <div className="mb-1 flex justify-between gap-2 text-xs">
                      <span>{player.role}</span>
                      <span className="text-white/60">{Math.round(player.available_pct)}% · {player.risk}</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-white/10">
                      <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(100, Math.max(0, player.available_pct))}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Panel>

        <Panel title={`${opp} player pools`} note="Champions struck through are gone for this game or locked">
          {scout?.pools.map((pl) => {
            const live = new Set(viablePool(pl.pool, draft).map((p) => p.champion));
            return (
              <div key={pl.player} className="mb-2 flex items-center gap-2">
                <span className="w-14 shrink-0 text-sm text-white/60">{pl.role}</span>
                <div className="flex flex-wrap gap-1.5">
                  {topPool(pl).map((p) => (
                    <div key={p.champion} title={`${p.champion}: ${p.games} games, ${p.win_rate}% wins, ${p.kda} KDA`} className={`flex items-center gap-1 rounded bg-ink/60 pr-1.5 ${live.has(p.champion) ? "" : "opacity-35 line-through"}`}>
                      <Icon id={p.champion} ver={ver} size={26} />
                      <span className={`text-xs ${p.win_rate >= 55 ? "text-c9" : p.win_rate < 45 ? "text-rose" : "text-white/70"}`}>{Math.round(p.win_rate)}%</span>
                    </div>))}
                </div>
              </div>);
          })}
        </Panel>

        {scout && (
          <Panel title="Macro tendencies" note={`${scout.macro.games} games sampled`}>
            {scout.macro.games === 0 ? <p className="text-sm text-white/60">No feed data for this team yet, so macro tendencies are unavailable. Picks, sides, win rates and pools are still shown.</p> : <>
              {[ ["Voidgrubs first", scout.macro.voidgrub_priority], ["Dragon first", scout.macro.dragon_priority] ].map(([l, v]) => (
                <div key={l as string} className="mb-2">
                  <div className="flex justify-between text-xs"><span>{l}</span><span>{Math.round((v as number) * 100)}%</span></div>
                  <div className="h-1.5 rounded-full bg-white/10"><div className="h-full rounded-full bg-gold" style={{ width: `${(v as number) * 100}%` }} /></div>
                </div>))}
              <p className="mb-2 mt-3 text-xs text-white/60">Most common jungle opening: <span className="text-white">{scout.macro.jungle_routes[0]?.route}</span></p>
              <svg viewBox="0 0 192 192" className="w-full max-w-[260px] rounded-md bg-ink" role="img" aria-label="Team positioning around objectives">
                {scout.macro.ward_heatmap.map((w) => <rect key={`${w.x}${w.y}`} x={w.x * 24} y={w.y * 24} width="23" height="23" rx="3" fill="#1BA7E8" opacity={0.08 + Math.min(w.n / 17, 1) * 0.85} />)}
                <circle cx="60" cy="60" r="16" fill="none" stroke="#E3B964" strokeDasharray="3 3" /><text x="60" y="64" fontSize="9" textAnchor="middle" fill="#E3B964">Grubs</text>
                <circle cx="132" cy="132" r="16" fill="none" stroke="#E3B964" strokeDasharray="3 3" /><text x="132" y="136" fontSize="9" textAnchor="middle" fill="#E3B964">Dragon</text>
              </svg>
              <p className="mt-1 text-xs text-white/50">Brighter squares show where this team stood when objectives were taken.</p>
            </>}
          </Panel>)}
      </div>

      {scout && (
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {(["blue", "red"] as Side[]).map((s) => (
            <Panel key={s} title={`${opp} on ${s} side`} note={`${scout.sides[s].games} games`}>
              <div className="flex flex-wrap gap-3">
                {scout.sides[s].picks.slice(0, 5).map((p) => <div key={p.champion} className="text-center text-xs"><Icon id={p.champion} ver={ver} size={36} /><div>{p.count}</div></div>)}
                <span className="mx-1 w-px bg-white/15" />
                {scout.sides[s].bans.slice(0, 5).map((p) => <div key={p.champion} className="text-center text-xs"><Icon id={p.champion} ver={ver} size={36} cls="grayscale opacity-70" /><div>{p.count}</div></div>)}
              </div>
              <p className="mt-2 text-xs text-white/50">Colored: most picked. Gray: most banned.</p>
            </Panel>))}
        </div>)}
    </main>
  );
}
