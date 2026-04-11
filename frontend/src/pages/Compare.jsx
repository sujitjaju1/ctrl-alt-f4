import { useState } from 'react';
import { Layers, FilePlus, FileText, Plus, Trash2, CheckCircle, AlertCircle, Globe } from 'lucide-react';

// Uses Vite dev-proxy so no CORS issues; falls back to direct URL in production
const BACKEND = import.meta.env.VITE_BACKEND_URL || '';

// ── helpers ──────────────────────────────────────────────────────────────────

function ScoreBadge({ score }) {
  const color =
    score >= 70 ? 'var(--success-color)' :
    score >= 45 ? 'var(--warning-color)' :
                  'var(--danger-color)';
  return (
    <span style={{ color, fontWeight: 700 }}>{score}/100</span>
  );
}

// ── sub-components ────────────────────────────────────────────────────────────

function ModeTab({ active, onClick, icon, label }) {
  return (
    <button
      onClick={onClick}
      style={{
        flex: 1,
        padding: '0.75rem 1rem',
        border: 'none',
        borderBottom: active ? '2px solid var(--primary-color)' : '2px solid transparent',
        background: 'transparent',
        color: active ? 'var(--primary-color)' : 'var(--text-secondary)',
        fontWeight: active ? 600 : 400,
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.5rem',
        transition: 'all 0.2s',
        fontSize: '0.95rem',
      }}
    >
      {icon}
      {label}
    </button>
  );
}

function PdfUploadPanel({ files, onChange }) {
  return (
    <div className="card" style={{ padding: '2.5rem', textAlign: 'center', borderStyle: 'dashed', borderWidth: '2px', maxWidth: '680px', margin: '0 auto' }}>
      <Layers size={44} color="var(--primary-color)" style={{ margin: '0 auto 1rem' }} />
      <h2 className="heading-md">Upload Policy PDFs</h2>
      <p className="text-sm" style={{ marginTop: '0.5rem', marginBottom: '2rem' }}>
        Select 2 or 3 PDF files at once — our engine will extract and compare them.
      </p>

      <input
        type="file"
        accept=".pdf"
        multiple
        id="pdfUpload"
        style={{ display: 'none' }}
        onChange={(e) => onChange(Array.from(e.target.files || []).slice(0, 3))}
      />
      <label htmlFor="pdfUpload" className="btn-outline" style={{ cursor: 'pointer' }}>
        Choose Files (up to 3)
      </label>

      {files.length > 0 && (
        <ul style={{ listStyle: 'none', padding: 0, marginTop: '1.5rem', textAlign: 'left', display: 'inline-block' }}>
          {files.map((f, i) => (
            <li key={i} className="text-sm" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
              <FilePlus size={14} color="var(--primary-color)" />
              {f.name}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function TextUploadPanel({ texts, onChange }) {
  const addSlot = () => {
    if (texts.length < 3) onChange([...texts, '']);
  };
  const removeSlot = (i) => {
    const updated = texts.filter((_, idx) => idx !== i);
    onChange(updated);
  };
  const updateSlot = (i, val) => {
    const updated = [...texts];
    updated[i] = val;
    onChange(updated);
  };

  return (
    <div style={{ maxWidth: '680px', margin: '0 auto' }}>
      <p className="text-sm" style={{ marginBottom: '1.25rem', textAlign: 'center' }}>
        Paste the policy details (features, premiums, clauses) from each insurer's website.
      </p>

      {texts.map((text, i) => (
        <div key={i} style={{ marginBottom: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
            <label className="label-text">Policy {i + 1}</label>
            {texts.length > 2 && (
              <button
                onClick={() => removeSlot(i)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--danger-color)', display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '0.8rem' }}
              >
                <Trash2 size={13} /> Remove
              </button>
            )}
          </div>
          <textarea
            className="input-field"
            rows={5}
            placeholder={`Paste policy ${i + 1} details here — plan name, sum insured, premium, waiting period, co-pay, exclusions…`}
            value={text}
            onChange={(e) => updateSlot(i, e.target.value)}
            style={{ resize: 'vertical', fontFamily: 'inherit', fontSize: '0.875rem' }}
          />
        </div>
      ))}

      {texts.length < 3 && (
        <button
          onClick={addSlot}
          className="btn-outline"
          style={{ marginTop: '0.5rem', padding: '0.5rem 1rem', fontSize: '0.875rem' }}
        >
          <Plus size={14} /> Add Policy {texts.length + 1}
        </button>
      )}
    </div>
  );
}

function ResultsTable({ results }) {
  const recommended = results.find(r => r.recommended);
  const ROWS = [
    { label: 'Premium',       key: 'premium' },
    { label: 'Risk Score',    key: 'score',   render: (v) => <ScoreBadge score={v} /> },
    { label: 'Co-Pay',        key: 'copay' },
    { label: 'Room Rent Cap', key: 'caps' },
    { label: 'Restoration',   key: 'restore' },
  ];

  return (
    <div>
      {/* ── Comparison table ── */}
      <div style={{ overflowX: 'auto', paddingBottom: '1rem' }}>
        <div style={{ display: 'flex', gap: '1.25rem', minWidth: '720px' }}>

          {/* Feature labels column */}
          <div style={{ flex: '0 0 180px', display: 'flex', flexDirection: 'column', paddingTop: '5.5rem' }}>
            {ROWS.map(row => (
              <div key={row.key} className="label-text" style={{ padding: '1rem', borderBottom: '1px solid var(--border-color)', height: '60px', display: 'flex', alignItems: 'center' }}>
                {row.label}
              </div>
            ))}
          </div>

          {/* Policy columns */}
          {results.map((policy, idx) => (
            <div
              key={idx}
              className="card"
              style={{
                flex: 1,
                padding: 0,
                overflow: 'hidden',
                border: policy.recommended ? '2px solid var(--primary-color)' : '1px solid var(--border-color)',
                transform: 'none',   /* disable card hover lift inside table */
              }}
            >
              {policy.recommended && (
                <div style={{ background: 'var(--primary-color)', color: '#fff', textAlign: 'center', padding: '0.3rem', fontSize: '0.72rem', fontWeight: 700, letterSpacing: '0.05em' }}>
                  ★ RECOMMENDED
                </div>
              )}
              {/* Header */}
              <div style={{ padding: '1.25rem', textAlign: 'center', borderBottom: '1px solid var(--border-color)', background: 'var(--bg-secondary)', minHeight: policy.recommended ? '4.2rem' : '5.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>{policy.insurer}</h3>
              </div>
              {/* Data rows */}
              {ROWS.map(row => (
                <div key={row.key} style={{ padding: '1rem', borderBottom: '1px solid var(--border-color)', textAlign: 'center', height: '60px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  {row.render ? row.render(policy[row.key]) : policy[row.key]}
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* ── Why Recommended ── */}
      {recommended && (
        <div className="card" style={{ marginTop: '1.75rem', borderColor: 'var(--primary-color)', maxWidth: '860px', margin: '1.75rem auto 0' }}>
          <h3 className="heading-md" style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <CheckCircle size={20} color="var(--primary-color)" />
            Why <span style={{ color: 'var(--primary-color)', marginLeft: '0.35rem' }}>{recommended.insurer}</span>&nbsp;is Recommended
          </h3>

          {/* Recommendation reasons */}
          {(recommended.recommendation_reasons || []).length > 0 && (
            <ul style={{ listStyle: 'none', padding: 0, marginBottom: recommended.web_insight ? '1rem' : 0 }}>
              {recommended.recommendation_reasons.map((reason, i) => (
                <li key={i} style={{ display: 'flex', gap: '0.6rem', marginBottom: '0.6rem', alignItems: 'flex-start' }}>
                  <CheckCircle size={16} color="var(--success-color)" style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span className="text-body" style={{ color: 'var(--text-primary)' }}>{reason}</span>
                </li>
              ))}
            </ul>
          )}

          {/* Web insight */}
          {recommended.web_insight && (
            <div style={{ display: 'flex', gap: '0.6rem', alignItems: 'flex-start', padding: '0.75rem', background: 'var(--bg-secondary)', borderRadius: '6px', marginTop: '0.5rem' }}>
              <Globe size={15} color="var(--text-secondary)" style={{ flexShrink: 0, marginTop: '2px' }} />
              <span className="text-sm">{recommended.web_insight}</span>
            </div>
          )}
        </div>
      )}

      {/* ── Other policies — quick notes ── */}
      {results.filter(r => !r.recommended && (r.recommendation_reasons || []).length > 0).length > 0 && (
        <div style={{ marginTop: '1.5rem', maxWidth: '860px', margin: '1.5rem auto 0', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
          {results.filter(r => !r.recommended).map((policy, idx) => (
            <div key={idx} className="card" style={{ padding: '1rem' }}>
              <h4 style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: '0.6rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <AlertCircle size={15} color="var(--warning-color)" />
                {policy.insurer}
              </h4>
              <ul style={{ listStyle: 'none', padding: 0 }}>
                {(policy.recommendation_reasons || []).map((r, i) => (
                  <li key={i} className="text-sm" style={{ marginBottom: '0.35rem', paddingLeft: '0.25rem' }}>• {r}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Main page component ───────────────────────────────────────────────────────

export default function Compare({ isAuthenticated }) {
  const [mode, setMode]               = useState('pdf');   // 'pdf' | 'text'
  const [pdfFiles, setPdfFiles]       = useState([]);
  const [texts, setTexts]             = useState(['', '']); // start with 2 slots
  const [isProcessing, setIsProcessing] = useState(false);
  const [results, setResults]         = useState(null);
  const [error, setError]             = useState('');

  const canSubmitPdf  = pdfFiles.length >= 2;
  const canSubmitText = texts.filter(t => t.trim().length > 50).length >= 2;
  const canSubmit     = mode === 'pdf' ? canSubmitPdf : canSubmitText;

  const handleCompare = async () => {
    setError('');
    setIsProcessing(true);
    setResults(null);

    try {
      const formData = new FormData();

      if (mode === 'pdf') {
        const named = ['pdf1', 'pdf2', 'pdf3'];
        pdfFiles.slice(0, 3).forEach((f, i) => formData.append(named[i], f));
      } else {
        const filled = texts.filter(t => t.trim().length > 0).slice(0, 3);
        formData.append('texts', JSON.stringify(filled));
      }

      const res = await fetch(`${BACKEND}/compare-smart`, {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Server error ${res.status}`);
      }

      const data = await res.json();
      setResults(data);
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setPdfFiles([]);
    setTexts(['', '']);
    setError('');
  };

  return (
    <div className="container" style={{ marginTop: '2rem', paddingBottom: '4rem' }}>
      <h1 className="heading-lg" style={{ marginBottom: '0.4rem' }}>Compare Policies</h1>
      <p className="text-body" style={{ marginBottom: '2rem' }}>
        Upload 2–3 policies side-by-side. Our engine combines formula scoring, LLM analysis and live web data to find the winner.
      </p>

      {/* ── Mode tabs ── */}
      {!results && (
        <div style={{ display: 'flex', borderBottom: '1px solid var(--border-color)', marginBottom: '2rem', maxWidth: '680px', margin: '0 auto 2rem' }}>
          <ModeTab
            active={mode === 'pdf'}
            onClick={() => { setMode('pdf'); setError(''); }}
            icon={<Layers size={16} />}
            label="Upload PDFs"
          />
          <ModeTab
            active={mode === 'text'}
            onClick={() => { setMode('text'); setError(''); }}
            icon={<FileText size={16} />}
            label="Paste Policy Text"
          />
        </div>
      )}

      {/* ── Upload panels ── */}
      {!isProcessing && !results && (
        <>
          {mode === 'pdf'
            ? <PdfUploadPanel files={pdfFiles} onChange={setPdfFiles} />
            : <TextUploadPanel texts={texts} onChange={setTexts} />
          }

          {error && (
            <p style={{ color: 'var(--danger-color)', textAlign: 'center', marginTop: '1rem', fontSize: '0.9rem' }}>
              ⚠ {error}
            </p>
          )}

          <div style={{ textAlign: 'center', marginTop: '2rem' }}>
            <button
              className="btn-primary"
              onClick={handleCompare}
              disabled={!canSubmit}
              style={{ opacity: canSubmit ? 1 : 0.5, cursor: canSubmit ? 'pointer' : 'not-allowed' }}
            >
              {!canSubmit
                ? (mode === 'pdf' ? 'Select at least 2 PDFs' : 'Fill in at least 2 policy texts')
                : 'Compare Now'}
            </button>
          </div>
        </>
      )}

      {/* ── Loading ── */}
      {isProcessing && (
        <div className="card" style={{ textAlign: 'center', padding: '4rem 2rem', maxWidth: '680px', margin: '0 auto' }}>
          <div style={{ width: '48px', height: '48px', border: '4px solid var(--border-color)', borderTopColor: 'var(--primary-color)', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto 1.5rem' }} />
          <h2 className="heading-md">Analysing Policies…</h2>
          <p className="text-sm" style={{ marginTop: '0.5rem' }}>Extracting clauses · running 13 formulas · searching the web · asking AI</p>
        </div>
      )}

      {/* ── Results ── */}
      {results && (
        <>
          <ResultsTable results={results} />
          <div style={{ textAlign: 'center', marginTop: '2.5rem' }}>
            <button className="btn-outline" onClick={handleReset}>Compare New Policies</button>
          </div>
        </>
      )}
    </div>
  );
}
