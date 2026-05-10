import { useState } from 'react';
import { Button } from './primitives';

/**
 * <CalculatorRunner calc apiUrl onClose />
 *
 * Reactive form for any calculator schema returned by GET /calculators.
 * Replaces the bare JSON-pre dump with a styled, color-coded result
 * panel and per-calculator visualizations:
 *
 *   feed_ration            → DM / CP / ME stat cards + suggested mix bar
 *   pasteurization_eq      → log-reduction meter + canonical comparison
 *   scc_severity           → color-coded severity bar with vet-referral chip
 *   cold_chain_risk        → risk band bar + microbial growth read-out
 *   adulteration_test_…    → matched tests as cards
 *   cip_cycle              → numbered timeline of the 5 steps
 *
 * Inputs auto-build from `calc.inputs[]` (number, enum, string).
 * Number inputs include a slider when min+max are defined.
 *
 * Header colour follows the calculator's owning module accent (passed in).
 */
export default function CalculatorRunner({ calc, apiUrl, onClose, accent = '#0F4C3A' }) {
  const initial = Object.fromEntries(
    calc.inputs.map((i) => [i.name, i.default ?? (i.type === 'number' ? 0 : '')])
  );
  const [values, setValues] = useState(initial);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const setField = (name, val) => setValues((v) => ({ ...v, [name]: val }));
  const reset = () => { setValues(initial); setResult(null); setErr(null); };

  const submit = async () => {
    setBusy(true); setErr(null); setResult(null);
    try {
      const res = await fetch(`${apiUrl}/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ calculator_id: calc.id, payload: values }),
      });
      const data = await res.json();
      if (data.status === 'success') setResult(data.result);
      else setErr(data.error || 'Unknown error');
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const tint = `color-mix(in srgb, ${accent} 12%, transparent)`;

  return (
    <div
      className="rounded-xl border overflow-hidden"
      style={{
        borderColor: 'var(--color-border)',
        backgroundColor: 'var(--color-bg-elevated)',
        boxShadow: 'var(--shadow-sm)',
      }}
    >
      {/* Header strip — accent-tinted */}
      <div
        className="flex items-center justify-between gap-2 px-3 py-2"
        style={{ backgroundColor: tint }}
      >
        <div className="flex items-center gap-2 min-w-0">
          <span
            className="material-symbols-outlined text-[18px] flex-shrink-0"
            style={{ color: accent }}
            aria-hidden
          >calculate</span>
          <h5
            className="font-semibold text-sm truncate"
            style={{ color: 'var(--color-ink-primary)', fontFamily: 'var(--font-display)' }}
          >
            {calc.label}
          </h5>
        </div>
        <button
          onClick={onClose}
          className="text-[16px] hover:scale-110 transition-transform"
          style={{ color: 'var(--color-ink-muted)' }}
          aria-label="Close calculator"
        >
          <span className="material-symbols-outlined text-[18px]">close</span>
        </button>
      </div>

      <div className="p-3">
        <p className="text-[11px] mb-3" style={{ color: 'var(--color-ink-secondary)' }}>
          {calc.description}
        </p>

        {/* Inputs */}
        <div className="space-y-3">
          {calc.inputs.map((inp) => (
            <Field key={inp.name} inp={inp} value={values[inp.name]} onChange={setField} accent={accent} />
          ))}
        </div>

        {/* Action row */}
        <div className="mt-4 flex items-center gap-2">
          <button
            onClick={submit}
            disabled={busy}
            className="flex-1 btn-v2 variant-primary size-sm"
            style={{ backgroundColor: accent }}
          >
            {busy ? (
              <>
                <span className="inline-block w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin" aria-hidden />
                Computing…
              </>
            ) : (
              <>
                <span className="material-symbols-outlined text-[16px]">play_arrow</span>
                Run
              </>
            )}
          </button>
          <button onClick={reset} className="btn-v2 variant-ghost size-sm" title="Reset to defaults">
            <span className="material-symbols-outlined text-[16px]">restart_alt</span>
          </button>
        </div>

        {err && (
          <div
            className="mt-3 px-3 py-2 rounded-md text-xs"
            style={{
              backgroundColor: 'color-mix(in srgb, var(--color-danger) 10%, transparent)',
              color: 'var(--color-danger)',
              border: '1px solid color-mix(in srgb, var(--color-danger) 30%, transparent)',
            }}
          >
            <strong>Error:</strong> {err}
          </div>
        )}

        {/* Result panel — calculator-specific renderer */}
        {result && (
          <div className="mt-4">
            <ResultPanel calcId={calc.id} result={result} accent={accent} />
            <CopyResultButton result={result} accent={accent} />
          </div>
        )}
      </div>
    </div>
  );
}

/* ─────────────────────────── input field ─────────────────────────── */

function Field({ inp, value, onChange, accent }) {
  const isNumber = inp.type === 'number';
  const hasRange = isNumber && inp.min !== undefined && inp.max !== undefined;
  const labelText = `${inp.label}${inp.unit ? ` (${inp.unit})` : ''}`;

  return (
    <div>
      <label
        className="flex items-center justify-between text-[10.5px] font-bold uppercase tracking-wider mb-1"
        style={{ color: 'var(--color-ink-secondary)' }}
      >
        <span>{labelText}</span>
        {isNumber && (
          <span className="font-mono text-[11px]" style={{ color: accent }}>{value}</span>
        )}
      </label>

      {inp.type === 'enum' ? (
        <div className="flex flex-wrap gap-1">
          {(inp.options || []).map((o) => {
            const active = value === o;
            return (
              <button
                key={o}
                type="button"
                onClick={() => onChange(inp.name, o)}
                className="px-2 py-1 rounded-md text-[11px] font-medium transition-all border"
                style={{
                  backgroundColor: active ? accent : 'var(--color-bg-tinted)',
                  color: active ? '#FFFFFF' : 'var(--color-ink-secondary)',
                  borderColor: active ? accent : 'var(--color-border)',
                }}
              >
                {o.replace('_', ' ')}
              </button>
            );
          })}
        </div>
      ) : isNumber ? (
        <div className="flex items-center gap-2">
          <input
            type="number"
            value={value}
            min={inp.min}
            max={inp.max}
            onChange={(e) => onChange(inp.name, Number(e.target.value))}
            className="w-20 px-2 py-1 border rounded-md text-xs font-mono"
            style={{
              backgroundColor: 'var(--color-bg-tinted)',
              borderColor: 'var(--color-border)',
              color: 'var(--color-ink-primary)',
            }}
          />
          {hasRange && (
            <input
              type="range"
              min={inp.min}
              max={inp.max}
              step={(inp.max - inp.min) > 100 ? 1 : ((inp.max - inp.min) > 10 ? 0.5 : 0.1)}
              value={value}
              onChange={(e) => onChange(inp.name, Number(e.target.value))}
              className="flex-1 accent-current"
              style={{ accentColor: accent }}
            />
          )}
        </div>
      ) : (
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(inp.name, e.target.value)}
          className="w-full px-2 py-1.5 border rounded-md text-xs"
          style={{
            backgroundColor: 'var(--color-bg-tinted)',
            borderColor: 'var(--color-border)',
            color: 'var(--color-ink-primary)',
          }}
          placeholder={inp.default}
        />
      )}
    </div>
  );
}

/* ─────────────────────── per-calculator results ────────────────── */

function ResultPanel({ calcId, result, accent }) {
  if (!result) return null;
  switch (calcId) {
    case 'feed_ration':              return <FeedRationResult r={result} accent={accent} />;
    case 'pasteurization_eq':        return <PasteurizationResult r={result} accent={accent} />;
    case 'scc_severity':             return <SccResult r={result} accent={accent} />;
    case 'cold_chain_risk':          return <ColdChainResult r={result} accent={accent} />;
    case 'adulteration_test_selector': return <AdulterationResult r={result} accent={accent} />;
    case 'cip_cycle':                return <CipCycleResult r={result} accent={accent} />;
    default:                         return <RawJsonResult r={result} />;
  }
}

function StatCard({ label, value, unit, accent, tone = 'neutral' }) {
  const toneColor = tone === 'good' ? 'var(--color-success)'
    : tone === 'warn' ? 'var(--color-warning)'
    : tone === 'bad' ? 'var(--color-danger)'
    : accent;
  return (
    <div
      className="rounded-md px-3 py-2 border"
      style={{
        backgroundColor: 'var(--color-bg-tinted)',
        borderColor: 'var(--color-border)',
      }}
    >
      <div className="text-[9.5px] font-bold uppercase tracking-wider" style={{ color: 'var(--color-ink-muted)' }}>
        {label}
      </div>
      <div className="font-mono font-semibold text-base mt-0.5" style={{ color: toneColor }}>
        {value}{unit && <span className="text-[10px] ml-0.5 opacity-70">{unit}</span>}
      </div>
    </div>
  );
}

function Bar({ pct, color, height = 8 }) {
  return (
    <div
      className="rounded-full overflow-hidden border"
      style={{ height, backgroundColor: 'var(--color-bg-tinted)', borderColor: 'var(--color-border)' }}
    >
      <div
        className="h-full transition-all duration-700"
        style={{ width: `${Math.max(0, Math.min(100, pct))}%`, backgroundColor: color }}
      />
    </div>
  );
}

/* ─────────────────────── Feed ration ─────────────────────── */
function FeedRationResult({ r, accent }) {
  const t = r.targets || {};
  const mix = r.suggested_mix_kg_as_fed || {};
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2">
        <StatCard label="Dry-matter intake"      value={t.dmi_kg}            unit="kg/d"     accent={accent} />
        <StatCard label="Crude protein"          value={t.cp_g_per_day}      unit="g/d"      accent={accent} />
        <StatCard label="ME"                     value={t.me_mcal_per_day}   unit="Mcal/d"   accent={accent} />
        <StatCard label="ME density"             value={t.me_density_mcal_per_kg_dm} unit="Mcal/kg DM" accent={accent} />
      </div>
      <div>
        <div className="text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-ink-muted)' }}>
          Suggested ration mix (as fed)
        </div>
        <ul className="space-y-1 text-[11px] font-mono">
          {Object.entries(mix).map(([k, v]) => (
            <li key={k} className="flex justify-between" style={{ color: 'var(--color-ink-primary)' }}>
              <span>{k.replace(/_/g, ' ')}</span>
              <span style={{ color: accent }}>{v} kg</span>
            </li>
          ))}
        </ul>
      </div>
      {r.warnings?.length > 0 && (
        <div
          className="text-[11px] p-2 rounded border-l-4"
          style={{
            backgroundColor: 'color-mix(in srgb, var(--color-warning) 8%, transparent)',
            borderLeftColor: 'var(--color-warning)',
            color: 'var(--color-ink-primary)',
          }}
        >
          {r.warnings.map((w, i) => (<div key={i}>⚠ {w}</div>))}
        </div>
      )}
      {r.notes?.length > 0 && (
        <ul className="text-[10.5px] list-disc pl-4 space-y-0.5" style={{ color: 'var(--color-ink-muted)' }}>
          {r.notes.map((n, i) => (<li key={i}>{n}</li>))}
        </ul>
      )}
    </div>
  );
}

/* ──────────────── Pasteurization equivalence ──────────────── */
function PasteurizationResult({ r, accent }) {
  const res = r.results || {};
  const passes = res.passes_target;
  const tone = passes ? 'good' : 'bad';
  const logRed = res.log_reduction_achieved;
  // Visual log-reduction meter (0-15 log scale)
  const meterPct = Math.min(100, (logRed / 15) * 100);
  const targetPct = Math.min(100, (5 / 15) * 100);

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2">
        <StatCard label="D-value at T"     value={res.d_value_at_T_s}    unit="s"  accent={accent} />
        <StatCard label="Log reduction"    value={logRed}                          accent={accent} tone={tone} />
        <StatCard label="Time for target"  value={res.time_for_target_log_human}   accent={accent} />
        <StatCard label="≡ at HTST 72°C"   value={res.equivalent_time_at_ref_s + ' s'} accent={accent} />
      </div>

      <div>
        <div className="flex justify-between text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-ink-muted)' }}>
          <span>Log-reduction meter</span>
          <span style={{ color: passes ? 'var(--color-success)' : 'var(--color-danger)' }}>
            {passes ? '✓ passes 5-log' : '✗ insufficient'}
          </span>
        </div>
        <div className="relative">
          <Bar pct={meterPct} color={passes ? 'var(--color-success)' : 'var(--color-danger)'} height={10} />
          {/* 5-log target line */}
          <div className="absolute top-0 bottom-0 border-l-2 border-dashed pointer-events-none" style={{
            left: `${targetPct}%`,
            borderColor: 'var(--color-ink-secondary)',
          }} />
        </div>
        <div className="text-[10px] mt-1" style={{ color: 'var(--color-ink-muted)' }}>
          Dashed line = 5-log target. Achieved: <strong>{logRed}-log</strong>
        </div>
      </div>

      <div>
        <div className="text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-ink-muted)' }}>
          Canonical treatments (5-log @ each)
        </div>
        <table className="w-full text-[10.5px]">
          <tbody>
            {Object.entries(r.canonical_treatments || {}).map(([k, v]) => (
              <tr key={k} className="border-t" style={{ borderColor: 'var(--color-border)' }}>
                <td className="py-1 font-mono" style={{ color: 'var(--color-ink-primary)' }}>{k.replace('_', ' ')}</td>
                <td className="py-1 text-right font-mono" style={{ color: accent }}>{v.time_for_5_log_human}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="text-[11px] italic px-2 py-1 rounded" style={{
        color: 'var(--color-ink-secondary)',
        backgroundColor: 'var(--color-bg-tinted)',
      }}>
        {r.interpretation}
      </div>
    </div>
  );
}

/* ─────────────────────── SCC severity ─────────────────────── */
function SccResult({ r, accent }) {
  const scc = r.inputs?.scc_cells_per_ml || 0;
  // Map SCC to a 0-100 visual scale (log-ish), capped at 1.5M
  const cap = 1_500_000;
  const pct = Math.min(100, (scc / cap) * 100);
  const bandColor =
    r.band === 'normal' ? 'var(--color-success)' :
    r.band === 'borderline' ? '#9CB446' :
    r.band === 'subclinical' ? 'var(--color-warning)' :
    r.band === 'moderate-subclinical' ? '#D2702A' :
    'var(--color-danger)';
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2">
        <StatCard label="SCC" value={scc.toLocaleString()} unit="cells/mL" accent={accent} />
        <StatCard label="Severity" value={r.severity} accent={accent}
          tone={r.vet_referral_required ? 'bad' : 'good'} />
      </div>
      <div>
        <div className="flex justify-between text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-ink-muted)' }}>
          <span>Severity band</span>
          <span className="font-mono">{r.band}</span>
        </div>
        <Bar pct={pct} color={bandColor} height={10} />
        <div className="flex justify-between text-[9px] mt-1 font-mono" style={{ color: 'var(--color-ink-muted)' }}>
          <span>0</span><span>200k</span><span>500k</span><span>1M</span><span>1.5M</span>
        </div>
      </div>
      <StatCard label="Estimated yield loss" value={r.estimated_yield_loss_pct} unit="%" accent={accent}
        tone={r.estimated_yield_loss_pct >= 10 ? 'bad' : r.estimated_yield_loss_pct >= 3 ? 'warn' : 'good'} />
      {r.vet_referral_required && (
        <div
          className="px-3 py-2 rounded-md border-l-4 text-[11px]"
          style={{
            backgroundColor: 'color-mix(in srgb, var(--color-danger) 10%, transparent)',
            borderLeftColor: 'var(--color-danger)',
            color: 'var(--color-ink-primary)',
          }}
        >
          🩺 <strong>Vet referral required.</strong> {r.action}
        </div>
      )}
      {!r.vet_referral_required && r.action && (
        <div className="text-[11px]" style={{ color: 'var(--color-ink-secondary)' }}>{r.action}</div>
      )}
      <div className="text-[10px] italic" style={{ color: 'var(--color-ink-muted)' }}>
        {r.regulatory_note}
      </div>
    </div>
  );
}

/* ──────────────────── Cold-chain risk ──────────────────── */
function ColdChainResult({ r, accent }) {
  const res = r.results || {};
  const band = r.risk_band;
  const bandColor =
    band === 'low' ? 'var(--color-success)' :
    band === 'medium' ? 'var(--color-warning)' :
    band === 'high' ? '#D2702A' :
    'var(--color-danger)';
  const finalLog = res.final_log_cfu_per_ml || 0;
  const pct = Math.min(100, (finalLog / 9) * 100); // 9 = practical max log
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2">
        <StatCard label="Final log" value={finalLog} unit="log CFU/mL" accent={accent}
          tone={band === 'low' ? 'good' : band === 'medium' ? 'warn' : 'bad'} />
        <StatCard label="Final count" value={res.final_cfu_per_ml?.toLocaleString()} unit="CFU/mL" accent={accent} />
      </div>
      <div>
        <div className="flex justify-between text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-ink-muted)' }}>
          <span>Microbial growth</span>
          <span style={{ color: bandColor }}>{band.toUpperCase()}</span>
        </div>
        <Bar pct={pct} color={bandColor} height={10} />
      </div>
      <div
        className="px-3 py-2 rounded-md border-l-4 text-[11px]"
        style={{
          backgroundColor: `color-mix(in srgb, ${bandColor} 10%, transparent)`,
          borderLeftColor: bandColor,
          color: 'var(--color-ink-primary)',
        }}
      >
        {r.recommended_action}
      </div>
      <div className="text-[10px] italic" style={{ color: 'var(--color-ink-muted)' }}>
        {r.fssai_reference}
      </div>
    </div>
  );
}

/* ───────────────── Adulteration test selector ───────────────── */
function AdulterationResult({ r, accent }) {
  if (!r.matches?.length) {
    return (
      <div className="text-[12px]" style={{ color: 'var(--color-ink-secondary)' }}>
        <strong>No exact match.</strong> {r.fallback_advice}
      </div>
    );
  }
  return (
    <div className="space-y-2">
      {r.matches.map((m, i) => (
        <div key={i} className="rounded-md border p-2"
          style={{ borderColor: 'var(--color-border)', backgroundColor: 'var(--color-bg-tinted)' }}
        >
          <div className="text-[11px] mb-2" style={{ color: 'var(--color-ink-secondary)' }}>{m.explanation}</div>
          {m.tests.map((t, j) => (
            <div key={j} className="mt-2 first:mt-0">
              <div className="font-semibold text-[12px]" style={{ color: accent }}>{t.name}</div>
              <div className="text-[10.5px]" style={{ color: 'var(--color-ink-secondary)' }}>
                <strong>Principle:</strong> {t.principle}
              </div>
              <div className="text-[10.5px]" style={{ color: 'var(--color-ink-secondary)' }}>
                <strong>Procedure:</strong> {t.procedure}
              </div>
            </div>
          ))}
        </div>
      ))}
      {r.regulatory_note && (
        <div className="text-[10px] italic px-2 py-1 rounded"
          style={{ color: 'var(--color-ink-muted)', backgroundColor: 'var(--color-bg-tinted)' }}>
          {r.regulatory_note}
        </div>
      )}
    </div>
  );
}

/* ─────────────────────── CIP cycle ─────────────────────── */
function CipCycleResult({ r, accent }) {
  return (
    <div className="space-y-2">
      <div className="text-[11px] mb-1" style={{ color: 'var(--color-ink-muted)' }}>
        Total active cycle: <strong style={{ color: accent }}>{r.total_active_minutes} min</strong>
      </div>
      <ol className="space-y-1.5">
        {r.cycle.map((s) => (
          <li key={s.step} className="flex gap-2 items-start">
            <div
              className="w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 font-mono font-bold text-[11px]"
              style={{ backgroundColor: accent, color: '#FFFFFF' }}
            >
              {s.step}
            </div>
            <div className="flex-1 text-[11px]">
              <div className="font-semibold" style={{ color: 'var(--color-ink-primary)' }}>
                {s.name}
                <span className="font-mono font-normal ml-2 text-[10.5px]" style={{ color: accent }}>
                  {s.duration_min} min · {s.temperature_c} °C
                </span>
              </div>
              <div style={{ color: 'var(--color-ink-secondary)' }}>{s.agent} · {s.concentration}</div>
              <div className="italic text-[10px]" style={{ color: 'var(--color-ink-muted)' }}>{s.purpose}</div>
            </div>
          </li>
        ))}
      </ol>
      {r.optional_sanitiser_step && (
        <details className="mt-2">
          <summary className="cursor-pointer text-[11px] font-semibold" style={{ color: accent }}>
            + optional sanitiser step
          </summary>
          <div className="text-[10.5px] mt-1 pl-2" style={{ color: 'var(--color-ink-secondary)' }}>
            <div><strong>{r.optional_sanitiser_step.name}</strong></div>
            <div>{r.optional_sanitiser_step.agent} · {r.optional_sanitiser_step.concentration} · {r.optional_sanitiser_step.duration_min} min</div>
          </div>
        </details>
      )}
      <div
        className="text-[10px] italic px-2 py-1 rounded mt-2"
        style={{
          color: 'var(--color-warning)',
          backgroundColor: 'color-mix(in srgb, var(--color-warning) 8%, transparent)',
        }}
      >
        ⚠ {r.safety_note}
      </div>
    </div>
  );
}

/* ─────────────────────── fallback raw JSON ─────────────────────── */
function RawJsonResult({ r }) {
  return (
    <pre className="text-[10px] p-2 max-h-72 overflow-auto whitespace-pre-wrap rounded"
      style={{ backgroundColor: 'var(--color-bg-tinted)', color: 'var(--color-ink-primary)' }}>
      {JSON.stringify(r, null, 2)}
    </pre>
  );
}

/* ─────────────────────── Copy result button ─────────────────────── */
function CopyResultButton({ result, accent }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(JSON.stringify(result, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <button
      onClick={copy}
      className="mt-2 w-full text-[10.5px] font-medium flex items-center justify-center gap-1 py-1.5 rounded-md border transition-colors"
      style={{
        color: copied ? 'var(--color-success)' : accent,
        borderColor: 'var(--color-border)',
        backgroundColor: 'var(--color-bg-tinted)',
      }}
    >
      <span className="material-symbols-outlined text-[14px]">
        {copied ? 'check' : 'content_copy'}
      </span>
      {copied ? 'Copied to clipboard' : 'Copy result as JSON'}
    </button>
  );
}
