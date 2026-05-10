import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Button } from './primitives';

/**
 * <CalculatorsModal apiUrl calculators isOpen onClose />
 *
 * Lightweight replacement for the old SmartTools panel. Not a side rail —
 * just a centered popup that lists every calculator (read from
 * `/calculators` and passed in as `calculators`) and lets you fill an
 * input form for one and run it via `POST /calculate`. Intentionally
 * minimal because it's a "do one thing" surface, not a workbench.
 *
 * Two views:
 *   - List view: scrollable card grid of all six calculators.
 *   - Form view: the chosen calculator's inputs + Run button + result.
 */
export default function CalculatorsModal({ apiUrl, calculators = [], isOpen, onClose }) {
  const [selected, setSelected] = useState(null);  // a calculator definition
  const [values, setValues]     = useState({});    // current input values
  const [running, setRunning]   = useState(false);
  const [result, setResult]     = useState(null);
  const [error, setError]       = useState(null);

  // ESC closes; lock body scroll while open.
  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e) => { if (e.key === 'Escape') close(); };
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.body.style.overflow = prevOverflow;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]);

  const close = () => {
    setSelected(null);
    setValues({});
    setResult(null);
    setError(null);
    onClose?.();
  };

  const choose = (c) => {
    setSelected(c);
    // Seed values from defaults.
    const defaults = {};
    for (const inp of c.inputs || []) {
      if (inp.default != null) defaults[inp.name] = inp.default;
    }
    setValues(defaults);
    setResult(null);
    setError(null);
  };

  const run = async () => {
    if (!selected) return;
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${apiUrl}/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          calculator_id: selected.id,
          payload: values,
        }),
      });
      const data = await res.json();
      if (data?.status === 'success') {
        setResult(data.result || {});
      } else {
        setError(data?.error || 'Calculator failed');
      }
    } catch (e) {
      setError(String(e?.message || e));
    } finally {
      setRunning(false);
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          key="bg"
          className="fixed inset-0 z-[210] flex items-center justify-center p-4"
          style={{ backgroundColor: 'rgba(31, 51, 68, 0.55)' }}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          onClick={close}
          role="dialog"
          aria-modal="true"
          aria-label="Calculators"
        >
          <motion.div
            key="panel"
            className="relative w-full max-w-2xl max-h-[85vh] rounded-2xl shadow-2xl flex flex-col overflow-hidden"
            initial={{ opacity: 0, scale: 0.96, y: 12 }}
            animate={{ opacity: 1, scale: 1,    y: 0 }}
            exit={{    opacity: 0, scale: 0.96, y: 12 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
            onClick={(e) => e.stopPropagation()}
            style={{
              backgroundColor: 'var(--color-bg-elevated)',
              border: '1px solid var(--color-border)',
            }}
          >
            <header
              className="px-5 py-4 border-b flex items-center justify-between"
              style={{ borderColor: 'var(--color-border)' }}
            >
              <div className="flex items-center gap-2.5">
                {selected && (
                  <button
                    onClick={() => { setSelected(null); setResult(null); setError(null); }}
                    className="btn-v2 variant-icon size-sm"
                    title="Back to calculators"
                    aria-label="Back"
                  >
                    <span className="material-symbols-outlined text-[18px]">arrow_back</span>
                  </button>
                )}
                <span
                  className="material-symbols-outlined text-[20px]"
                  style={{ color: 'var(--color-brand-primary)' }}
                >
                  calculate
                </span>
                <h3
                  className="font-semibold text-base"
                  style={{
                    fontFamily: 'var(--font-display)',
                    color: 'var(--color-ink-primary)',
                  }}
                >
                  {selected ? selected.label : 'Calculators'}
                </h3>
              </div>
              <button
                onClick={close}
                className="btn-v2 variant-icon size-sm"
                title="Close"
                aria-label="Close"
              >
                <span className="material-symbols-outlined text-[18px]">close</span>
              </button>
            </header>

            <div className="flex-1 overflow-y-auto px-5 py-4">
              {!selected ? (
                <CalcList calculators={calculators} onPick={choose} />
              ) : (
                <CalcForm
                  calc={selected}
                  values={values}
                  onChange={setValues}
                  onRun={run}
                  running={running}
                  result={result}
                  error={error}
                />
              )}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function CalcList({ calculators, onPick }) {
  if (!calculators.length) {
    return (
      <p className="text-sm text-center py-10" style={{ color: 'var(--color-ink-muted)' }}>
        No calculators registered. Make sure the backend is running.
      </p>
    );
  }
  return (
    <ul className="grid sm:grid-cols-2 gap-3">
      {calculators.map((c) => (
        <li key={c.id}>
          <button
            type="button"
            onClick={() => onPick(c)}
            className="w-full text-left rounded-xl border p-4 transition-all"
            style={{
              backgroundColor: 'var(--color-bg-primary)',
              borderColor: 'var(--color-border)',
              color: 'var(--color-ink-primary)',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.borderColor = 'var(--color-brand-primary)';
              e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.borderColor = 'var(--color-border)';
              e.currentTarget.style.boxShadow = 'none';
            }}
          >
            <div className="flex items-center gap-2 mb-1.5">
              <span
                className="text-[10px] font-mono px-1.5 py-0.5 rounded"
                style={{
                  backgroundColor: 'var(--color-brand-soft)',
                  color: 'var(--color-brand-primary)',
                }}
              >
                {c.module || '—'}
              </span>
              <span className="font-semibold text-sm" style={{ fontFamily: 'var(--font-display)' }}>
                {c.label}
              </span>
            </div>
            <p
              className="text-[12.5px]"
              style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.5 }}
            >
              {c.description}
            </p>
          </button>
        </li>
      ))}
    </ul>
  );
}

function CalcForm({ calc, values, onChange, onRun, running, result, error }) {
  const setValue = (name, v) => onChange({ ...values, [name]: v });
  return (
    <div className="space-y-4">
      <p
        className="text-sm"
        style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.55 }}
      >
        {calc.description}
      </p>

      <div className="grid sm:grid-cols-2 gap-3">
        {(calc.inputs || []).map((inp) => (
          <Field key={inp.name} input={inp} value={values[inp.name]} onChange={(v) => setValue(inp.name, v)} />
        ))}
      </div>

      <div className="flex items-center gap-3 pt-2">
        <Button variant="primary" size="md" onClick={onRun} loading={running}>
          Run
        </Button>
        <span className="text-[11px]" style={{ color: 'var(--color-ink-muted)' }}>
          Calculation runs locally on the backend; no LLM call is made.
        </span>
      </div>

      {error && (
        <div
          className="rounded-md p-3 text-sm border"
          style={{
            color: 'var(--color-danger)',
            borderColor: 'var(--color-danger)',
            backgroundColor: 'color-mix(in srgb, var(--color-danger) 8%, transparent)',
          }}
        >
          {error}
        </div>
      )}

      {result && <ResultBlock result={result} />}
    </div>
  );
}

function Field({ input, value, onChange }) {
  const label = input.label || input.name;
  const id = `calc-${input.name}`;
  return (
    <label htmlFor={id} className="flex flex-col gap-1">
      <span
        className="text-[11px] font-bold uppercase tracking-wider"
        style={{ color: 'var(--color-ink-muted)' }}
      >
        {label}{input.unit ? ` (${input.unit})` : ''}
      </span>
      {input.type === 'enum' ? (
        <select
          id={id}
          value={value ?? input.default}
          onChange={(e) => onChange(e.target.value)}
          className="rounded-md border px-2.5 py-1.5 text-sm"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            borderColor: 'var(--color-border)',
            color: 'var(--color-ink-primary)',
          }}
        >
          {(input.options || []).map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      ) : input.type === 'number' ? (
        <input
          id={id}
          type="number"
          value={value ?? ''}
          min={input.min}
          max={input.max}
          step="any"
          onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))}
          className="rounded-md border px-2.5 py-1.5 text-sm"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            borderColor: 'var(--color-border)',
            color: 'var(--color-ink-primary)',
          }}
        />
      ) : (
        <input
          id={id}
          type="text"
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value)}
          className="rounded-md border px-2.5 py-1.5 text-sm"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            borderColor: 'var(--color-border)',
            color: 'var(--color-ink-primary)',
          }}
        />
      )}
    </label>
  );
}

function ResultBlock({ result }) {
  // Result is an arbitrary JSON tree from the backend. Render top-level
  // string/number entries as a neat key-value list and dump anything
  // nested as preformatted JSON underneath.
  const flat = {};
  const nested = {};
  for (const [k, v] of Object.entries(result || {})) {
    if (k === 'calculator_id') continue;
    if (v == null) continue;
    if (typeof v === 'object') nested[k] = v;
    else flat[k] = v;
  }
  return (
    <div
      className="rounded-lg border p-4"
      style={{
        backgroundColor: 'var(--color-brand-soft)',
        borderColor: 'var(--color-brand-primary)',
      }}
    >
      <div
        className="text-[10px] font-bold uppercase tracking-[0.18em] mb-3"
        style={{ color: 'var(--color-brand-primary)' }}
      >
        Result
      </div>
      <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1.5 text-[13px]">
        {Object.entries(flat).map(([k, v]) => (
          <div key={k} className="flex items-baseline gap-2">
            <dt className="font-mono text-[11px]" style={{ color: 'var(--color-ink-muted)' }}>
              {k}
            </dt>
            <dd className="font-semibold" style={{ color: 'var(--color-ink-primary)' }}>
              {String(v)}
            </dd>
          </div>
        ))}
      </dl>
      {Object.keys(nested).length > 0 && (
        <pre
          className="mt-3 text-[11px] p-2 rounded font-mono whitespace-pre-wrap break-words"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            color: 'var(--color-ink-secondary)',
            maxHeight: 240,
            overflowY: 'auto',
          }}
        >
          {JSON.stringify(nested, null, 2)}
        </pre>
      )}
    </div>
  );
}
