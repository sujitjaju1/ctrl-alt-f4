import { useState, useEffect, useRef, useCallback } from 'react';
import {
  Scale, Send, Download, ShieldAlert, CheckCircle,
  AlertTriangle, Clock, FileText, XCircle,
  Loader2, ListChecks, Gavel, Cpu, UserCheck, Lock, CreditCard, X,
  ExternalLink, Paperclip, MessageSquare, Calendar, TrendingUp,
  ChevronRight, CheckSquare, ChevronDown, Info,
} from 'lucide-react';

const API = '';

// ─── Markdown-lite renderer ───────────────────────────────────────────────────
function BotText({ text }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return (
    <span>
      {parts.map((p, i) =>
        p.startsWith('**') && p.endsWith('**')
          ? <strong key={i}>{p.slice(2, -2)}</strong>
          : <span key={i}>{p}</span>
      )}
    </span>
  );
}

// ─── Strength circle ──────────────────────────────────────────────────────────
function StrengthCircle({ score, size = 80 }) {
  const color =
    score >= 61 ? 'var(--success-color)' :
    score >= 31 ? 'var(--warning-color)' :
    'var(--danger-color)';
  return (
    <div style={{ position: 'relative', width: size, height: size, flexShrink: 0 }}>
      <svg viewBox="0 0 36 36" style={{ width: '100%', height: '100%', transform: 'rotate(-90deg)' }}>
        <circle cx="18" cy="18" r="15.9" fill="none" stroke="var(--border-color)" strokeWidth="2.5" />
        <circle cx="18" cy="18" r="15.9" fill="none" stroke={color} strokeWidth="2.5"
          strokeDasharray={`${score} 100`} strokeLinecap="round" />
      </svg>
      <div style={{
        position: 'absolute', inset: 0,
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
        fontWeight: 700, fontSize: size > 72 ? '1rem' : '0.85rem', color,
      }}>
        {score}
        <span style={{ fontSize: '0.55rem', fontWeight: 500, color: 'var(--text-secondary)' }}>/100</span>
      </div>
    </div>
  );
}

// ─── Case Strength — compact header ──────────────────────────────────────────
function CaseStrengthCard({ strength }) {
  const { score, bucket_label, supporting_points = [], weak_points = [] } = strength;
  const col = score >= 61 ? 'var(--success-color)' : score >= 31 ? 'var(--warning-color)' : 'var(--danger-color)';
  return (
    <div className="card" style={{ marginBottom: '1rem', borderTop: `4px solid ${col}` }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem', flexWrap: 'wrap' }}>
        <StrengthCircle score={score} size={76} />
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.2rem' }}>
            Case Strength
          </p>
          <span style={{
            background: col + '22', color: col, border: `1px solid ${col}44`,
            padding: '0.2rem 0.75rem', borderRadius: 20, fontSize: '0.875rem', fontWeight: 600,
          }}>
            {bucket_label}
          </span>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.6rem' }}>
            {supporting_points.slice(0, 2).map((pt, i) => (
              <div key={i} style={{ display: 'flex', gap: '0.35rem', alignItems: 'flex-start' }}>
                <CheckCircle size={13} color="var(--success-color)" style={{ flexShrink: 0, marginTop: 2 }} />
                <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{pt}</span>
              </div>
            ))}
            {weak_points.slice(0, 1).map((pt, i) => (
              <div key={i} style={{ display: 'flex', gap: '0.35rem', alignItems: 'flex-start' }}>
                <AlertTriangle size={13} color="var(--warning-color)" style={{ flexShrink: 0, marginTop: 2 }} />
                <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{pt}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── IRDAI Regulations card ───────────────────────────────────────────────────
function LegalBackingCard({ regulations }) {
  if (!regulations || regulations.length === 0) return (
    <p className="text-sm" style={{ color: 'var(--text-secondary)', fontStyle: 'italic' }}>No regulations retrieved.</p>
  );
  return (
    <div>
      {regulations.map((reg, i) => (
        <div key={i} style={{ borderLeft: '3px solid var(--primary-color)', paddingLeft: '1rem', marginBottom: '1.25rem' }}>
          <p style={{ fontWeight: 600, marginBottom: '0.25rem', fontSize: '0.9rem' }}>{reg.regulation_name}</p>
          <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>{reg.layman_explanation}</p>
          <p className="text-sm" style={{ color: 'var(--primary-color)', fontWeight: 500 }}>→ {reg.how_it_helps}</p>
        </div>
      ))}
    </div>
  );
}

// ─── Legal Precedents card ────────────────────────────────────────────────────
const _PREC = '#7C3AED';
function LegalPrecedentsCard({ precedentsData }) {
  if (!precedentsData) return null;
  const { precedents = [], fallback_message } = precedentsData;
  if (precedents.length === 0) return (
    <p className="text-sm" style={{ color: 'var(--text-secondary)', fontStyle: 'italic' }}>
      {fallback_message || 'No court precedents found. Consult an insurance law advocate for precedent-based backing.'}
    </p>
  );
  return (
    <div>
      <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '1.25rem' }}>
        Real Indian court judgments where policyholders won in similar situations.
      </p>
      {precedents.map((prec, i) => (
        <div key={i} style={{
          borderLeft: `3px solid ${_PREC}`, paddingLeft: '1rem',
          marginBottom: i < precedents.length - 1 ? '1.5rem' : 0,
          paddingBottom: i < precedents.length - 1 ? '1.5rem' : 0,
          borderBottom: i < precedents.length - 1 ? '1px solid var(--border-color)' : 'none',
        }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.5rem', alignItems: 'center' }}>
            <span style={{ background: `${_PREC}18`, color: _PREC, border: `1px solid ${_PREC}44`, padding: '0.15rem 0.6rem', borderRadius: 12, fontSize: '0.72rem', fontWeight: 700 }}>
              Case {i + 1}
            </span>
            {prec.court && <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{prec.court}</span>}
            {prec.year && <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>({prec.year})</span>}
          </div>
          {prec.case_name && <p style={{ fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.5rem', fontStyle: 'italic' }}>{prec.case_name}</p>}
          {prec.what_happened && (
            <div style={{ marginBottom: '0.5rem' }}>
              <span style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>What Happened</span>
              <p className="text-sm" style={{ color: 'var(--text-secondary)', marginTop: '0.15rem' }}>{prec.what_happened}</p>
            </div>
          )}
          {prec.why_it_applies && (
            <div style={{ marginBottom: '0.35rem' }}>
              <span style={{ fontSize: '0.7rem', fontWeight: 700, color: _PREC, textTransform: 'uppercase', letterSpacing: '0.05em' }}>Why This Applies</span>
              <p className="text-sm" style={{ color: _PREC, marginTop: '0.15rem', fontWeight: 500 }}>→ {prec.why_it_applies}</p>
            </div>
          )}
          {prec.citation && <p style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>Citation: {prec.citation}</p>}
        </div>
      ))}
    </div>
  );
}

// ─── Mini Help Chat (per escalation step) ────────────────────────────────────
function MiniChatPanel({ stepNumber, stepTitle, sessionId, chat, onSend }) {
  const [input, setInput] = useState('');
  const containerRef = useRef(null);

  useEffect(() => {
    if (containerRef.current) containerRef.current.scrollTop = containerRef.current.scrollHeight;
  }, [chat.messages]);

  const send = () => {
    const text = input.trim();
    if (!text || chat.loading) return;
    setInput('');
    onSend(stepNumber, stepTitle, text);
  };

  return (
    <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: 8, padding: '0.75rem', marginTop: '0.75rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: '0.5rem' }}>
        <MessageSquare size={14} color="var(--primary-color)" />
        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--primary-color)' }}>
          ClauseWise Help — Step {stepNumber}: {stepTitle}
        </span>
      </div>
      <div ref={containerRef} style={{ maxHeight: 180, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.5rem', marginBottom: '0.6rem' }}>
        {chat.messages.map((m, i) => (
          <div key={i} style={{ display: 'flex', justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start' }}>
            <div style={{
              maxWidth: '85%', padding: '0.45rem 0.75rem', borderRadius: 10, fontSize: '0.82rem', lineHeight: 1.5,
              background: m.role === 'user' ? 'var(--primary-color)' : 'var(--bg-primary)',
              color: m.role === 'user' ? '#fff' : 'var(--text-primary)',
              border: m.role === 'bot' ? '1px solid var(--border-color)' : 'none',
            }}>
              {m.content}
            </div>
          </div>
        ))}
        {chat.loading && (
          <div style={{ display: 'flex', gap: 4, padding: '0.35rem 0.6rem' }}>
            {[0,1,2].map(d => (
              <div key={d} style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--text-secondary)', animation: `bounce 1.2s ${d * 0.2}s infinite` }} />
            ))}
          </div>
        )}
      </div>
      <div style={{ display: 'flex', gap: '0.4rem' }}>
        <input
          className="input-field"
          style={{ flex: 1, height: '2.2rem', fontSize: '0.82rem' }}
          placeholder={`Ask about ${stepTitle}…`}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && send()}
          disabled={chat.loading}
        />
        <button className="btn-primary" style={{ padding: '0 0.75rem', height: '2.2rem', display: 'flex', alignItems: 'center' }} onClick={send} disabled={chat.loading || !input.trim()}>
          <Send size={13} />
        </button>
      </div>
    </div>
  );
}

// ─── Escalation Timeline ──────────────────────────────────────────────────────
const _stepColor = {
  pending:   'var(--border-color)',
  active:    'var(--primary-color)',
  helping:   'var(--warning-color)',
  resolved:  'var(--success-color)',
  escalated: 'var(--success-color)',
};

function StepDocRow({ doc }) {
  if (!doc) return null;
  return (
    <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.65rem' }}>
      <button
        className="btn-outline"
        style={{ fontSize: '0.75rem', padding: '0.3rem 0.75rem', display: 'flex', alignItems: 'center', gap: 5 }}
        onClick={doc.onAction}
        disabled={doc.loading}
      >
        {doc.loading
          ? <><Loader2 size={12} style={{ animation: 'spin 1s linear infinite' }} /> Generating…</>
          : <><Download size={12} /> {doc.label}</>}
      </button>
      {doc.link && (
        <a
          href={doc.link} target="_blank" rel="noopener noreferrer"
          style={{ fontSize: '0.75rem', padding: '0.3rem 0.75rem', display: 'inline-flex', alignItems: 'center', gap: 4, color: 'var(--primary-color)', border: '1px solid var(--primary-color)44', borderRadius: 6, textDecoration: 'none', fontWeight: 500 }}
        >
          <ExternalLink size={12} /> {doc.linkLabel}
        </a>
      )}
    </div>
  );
}

function EscalationTimeline({ steps, escalationState, onResolve, onNeedHelp, onNextStep, onHelpSend, helpChats, sessionId, stepDocs }) {
  if (!steps || steps.length === 0) return null;
  const { activeStep, stepStatuses } = escalationState;

  return (
    <div style={{ position: 'relative', paddingLeft: '2rem' }}>
      {/* Vertical grey line */}
      <div style={{ position: 'absolute', left: '0.65rem', top: 12, bottom: 12, width: 2, background: 'var(--border-color)', borderRadius: 2 }} />

      {steps.map((step, idx) => {
        const status    = stepStatuses[step.step] || 'pending';
        const isActive  = step.step === activeStep;
        const nodeColor = _stepColor[status] || 'var(--border-color)';
        const reached   = status !== 'pending';
        const doc       = stepDocs?.[step.step];

        return (
          <div key={step.step} style={{ position: 'relative', marginBottom: idx < steps.length - 1 ? '1.75rem' : 0 }}>

            {/* Timeline node */}
            <div style={{
              position: 'absolute', left: '-2rem', top: 3,
              width: 22, height: 22, borderRadius: '50%',
              background: status === 'pending' ? 'var(--bg-secondary)' : nodeColor,
              border: `2px solid ${nodeColor}`,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              transition: 'all 0.3s', zIndex: 1,
            }}>
              {status === 'resolved'  && <CheckCircle size={12} color="#fff" />}
              {status === 'escalated' && <ChevronRight size={12} color="#fff" />}
              {status === 'active'    && <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#fff' }} />}
              {status === 'helping'   && <MessageSquare size={11} color="#fff" />}
              {status === 'pending'   && <div style={{ width: 7, height: 7, borderRadius: '50%', background: 'var(--border-color)' }} />}
            </div>

            {/* Step body */}
            <div style={{ opacity: status === 'pending' ? 0.45 : 1, transition: 'opacity 0.3s' }}>

              {/* Title row */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.2rem', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: reached ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
                  {step.action}
                </span>
                {step.timeline && (
                  <span style={{ fontSize: '0.7rem', color: nodeColor, fontWeight: 500, display: 'flex', alignItems: 'center', gap: 3 }}>
                    <Clock size={10} /> {step.timeline}
                  </span>
                )}
                {status === 'resolved'  && <span style={{ fontSize: '0.7rem', color: 'var(--success-color)', fontWeight: 600 }}>✓ Resolved here</span>}
                {status === 'escalated' && <span style={{ fontSize: '0.7rem', color: 'var(--success-color)', fontWeight: 600 }}>→ Escalated</span>}
              </div>

              <p className="text-sm" style={{ color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '0.5rem' }}>
                {step.description}
              </p>

              {/* Per-step document/link — shown whenever the step has been reached */}
              {reached && <StepDocRow doc={doc} />}

              {/* ── Active: 3 buttons ── */}
              {isActive && status === 'active' && (
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.65rem' }}>
                  <button
                    className="btn-primary"
                    style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem', display: 'flex', alignItems: 'center', gap: 5, background: 'var(--success-color)', borderColor: 'var(--success-color)' }}
                    onClick={() => onResolve(step.step)}
                  >
                    <CheckCircle size={13} /> Problem Solved Here
                  </button>
                  <button
                    className="btn-outline"
                    style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem', display: 'flex', alignItems: 'center', gap: 5 }}
                    onClick={() => onNeedHelp(step.step, step.action)}
                  >
                    <MessageSquare size={13} /> Need Help at This Stage
                  </button>
                  <button
                    className="btn-outline"
                    style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem', display: 'flex', alignItems: 'center', gap: 5, color: 'var(--warning-color)', borderColor: 'var(--warning-color)44' }}
                    onClick={() => onNextStep(step.step)}
                  >
                    <ChevronRight size={13} /> Need to Go to Next Stage
                  </button>
                </div>
              )}

              {/* ── Resolved: thank-you card ── */}
              {status === 'resolved' && (
                <div style={{ background: 'var(--success-color)12', border: '1px solid var(--success-color)30', borderRadius: 8, padding: '0.65rem 0.85rem', marginTop: '0.65rem' }}>
                  <p style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--success-color)', marginBottom: '0.2rem', display: 'flex', alignItems: 'center', gap: 5 }}>
                    <CheckCircle size={13} /> We're glad we could be of help!
                  </p>
                  <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                    Your issue was resolved at this stage. If you still wish to track the next step, you can continue below.
                  </p>
                  <button
                    className="btn-outline"
                    style={{ fontSize: '0.75rem', padding: '0.3rem 0.75rem', display: 'flex', alignItems: 'center', gap: 4 }}
                    onClick={() => onNextStep(step.step)}
                  >
                    <ChevronRight size={12} /> Continue to next stage anyway
                  </button>
                </div>
              )}

              {/* ── Helping: mini chat + resolve/next buttons ── */}
              {isActive && status === 'helping' && helpChats[step.step] && (
                <>
                  <MiniChatPanel
                    stepNumber={step.step}
                    stepTitle={step.action}
                    sessionId={sessionId}
                    chat={helpChats[step.step]}
                    onSend={onHelpSend}
                  />
                  <div style={{ marginTop: '0.65rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                    <button
                      className="btn-primary"
                      style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem', display: 'flex', alignItems: 'center', gap: 5, background: 'var(--success-color)', borderColor: 'var(--success-color)' }}
                      onClick={() => onResolve(step.step)}
                    >
                      <CheckCircle size={13} /> Problem Solved Here
                    </button>
                    <button
                      className="btn-outline"
                      style={{ fontSize: '0.78rem', padding: '0.35rem 0.85rem', display: 'flex', alignItems: 'center', gap: 5, color: 'var(--warning-color)', borderColor: 'var(--warning-color)44' }}
                      onClick={() => onNextStep(step.step)}
                    >
                      <ChevronRight size={13} /> Need to Go to Next Stage
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Roadmap tab content ──────────────────────────────────────────────────────
function RoadmapTab({ plan, escalationState, onResolve, onNeedHelp, onNextStep, onHelpSend, helpChats, sessionId, onGroEmail, groEmailLoading, onIgms, igmsLoading, onConsumer, consumerLoading, onPetition, petitionLoading }) {
  if (!plan) return null;
  const { best_first_action, escalation_path = [], deadline_to_act, success_probability, evidence_checklist = [], what_not_to_say = [], expected_timeline } = plan;

  const stepDocs = {
    1: { onAction: onGroEmail,  loading: groEmailLoading,  label: 'Download GRO Complaint Email' },
    2: { onAction: onIgms,      loading: igmsLoading,      label: 'Download IGMS Complaint',      link: 'https://igms.irda.gov.in/',                   linkLabel: 'File on IGMS Portal' },
    3: { onAction: onPetition,  loading: petitionLoading,  label: 'Download Ombudsman Petition',  link: 'https://irdai.gov.in/web/guest/ombudsman',     linkLabel: 'Find Ombudsman Office' },
    4: { onAction: onConsumer,  loading: consumerLoading,  label: 'Download Consumer Complaint',  link: 'https://edaakhil.nic.in/',                     linkLabel: 'File Online (e-Daakhil)' },
  };

  return (
    <div>
      {best_first_action && (
        <div style={{ background: 'var(--primary-color)12', border: '1px solid var(--primary-color)30', borderRadius: 8, padding: '0.9rem 1rem', marginBottom: '1.5rem' }}>
          <p style={{ fontWeight: 700, marginBottom: '0.3rem', fontSize: '0.78rem', color: 'var(--primary-color)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Do This First
          </p>
          <p className="text-sm">{best_first_action}</p>
        </div>
      )}

      {/* Stats row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.75rem', marginBottom: '1.5rem' }}>
        {deadline_to_act && (
          <div style={{ background: 'var(--danger-color)10', border: '1px solid var(--danger-color)25', borderRadius: 8, padding: '0.65rem 0.85rem' }}>
            <p style={{ fontWeight: 700, fontSize: '0.7rem', color: 'var(--danger-color)', marginBottom: '0.2rem' }}>⚠ DEADLINE</p>
            <p className="text-sm">{deadline_to_act}</p>
          </div>
        )}
        {success_probability && (
          <div style={{ background: 'var(--success-color)10', border: '1px solid var(--success-color)25', borderRadius: 8, padding: '0.65rem 0.85rem' }}>
            <p style={{ fontWeight: 700, fontSize: '0.7rem', color: 'var(--success-color)', marginBottom: '0.2rem' }}>SUCCESS PROBABILITY</p>
            <p className="text-sm">{success_probability}</p>
          </div>
        )}
        {expected_timeline && (
          <div style={{ background: 'var(--bg-primary)', border: '1px solid var(--border-color)', borderRadius: 8, padding: '0.65rem 0.85rem' }}>
            <p style={{ fontWeight: 700, fontSize: '0.7rem', color: 'var(--text-secondary)', marginBottom: '0.2rem' }}>TIMELINE</p>
            <p className="text-sm">{expected_timeline}</p>
          </div>
        )}
      </div>

      {/* Escalation timeline */}
      {escalation_path.length > 0 && (
        <div style={{ marginBottom: '1.75rem' }}>
          <p style={{ fontWeight: 600, marginBottom: '1rem', fontSize: '0.9rem' }}>Escalation Path</p>
          <EscalationTimeline
            steps={escalation_path}
            escalationState={escalationState}
            onResolve={onResolve}
            onNeedHelp={onNeedHelp}
            onNextStep={onNextStep}
            onHelpSend={onHelpSend}
            helpChats={helpChats}
            sessionId={sessionId}
            stepDocs={stepDocs}
          />
        </div>
      )}

      {/* Evidence + what not to say */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
        {evidence_checklist.length > 0 && (
          <div>
            <p style={{ fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.88rem' }}>
              <ListChecks size={15} color="var(--primary-color)" /> Evidence Checklist
            </p>
            {evidence_checklist.map((item, i) => (
              <div key={i} style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.35rem', alignItems: 'flex-start' }}>
                <FileText size={13} color="var(--primary-color)" style={{ flexShrink: 0, marginTop: 2 }} />
                <span className="text-sm" style={{ color: 'var(--text-secondary)' }}>{item}</span>
              </div>
            ))}
          </div>
        )}
        {what_not_to_say.length > 0 && (
          <div>
            <p style={{ fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.88rem' }}>
              <XCircle size={15} color="var(--danger-color)" /> What NOT To Say
            </p>
            {what_not_to_say.map((item, i) => (
              <div key={i} style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.35rem', alignItems: 'flex-start' }}>
                <XCircle size={13} color="var(--danger-color)" style={{ flexShrink: 0, marginTop: 2 }} />
                <span className="text-sm" style={{ color: 'var(--text-secondary)' }}>{item}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Documents tab ────────────────────────────────────────────────────────────
const _docBtnStyle = { fontSize: '0.8rem', padding: '0.45rem 1rem', display: 'inline-flex', alignItems: 'center', gap: 5, width: '100%', justifyContent: 'center' };
const _extLinkStyle = { fontSize: '0.75rem', padding: '0.35rem 0.75rem', display: 'inline-flex', alignItems: 'center', gap: 4, color: 'var(--primary-color)', border: '1px solid var(--primary-color)44', borderRadius: 6, textDecoration: 'none', fontWeight: 500 };

function DocumentsTab({ sessionId, onGroEmail, groEmailLoading, onIgms, igmsLoading, onConsumer, consumerLoading, onPetition, petitionLoading }) {
  const docs = [
    {
      title: 'GRO Complaint Email',
      desc: 'Formal complaint to your insurer\'s Grievance Redressal Officer. Send this first — they must respond within 15 days.',
      action: onGroEmail,
      loading: groEmailLoading,
      label: 'Download GRO Email',
      link: null,
      step: 1,
    },
    {
      title: 'IRDAI IGMS Complaint',
      desc: 'Pre-filled complaint for the IRDAI IGMS portal. Use if the GRO fails to resolve your case within 15 days.',
      action: onIgms,
      loading: igmsLoading,
      label: 'Download IGMS Complaint',
      link: 'https://igms.irda.gov.in/',
      linkLabel: 'File on IGMS Portal',
      step: 2,
    },
    {
      title: 'Ombudsman Petition',
      desc: 'Formal petition for the Insurance Ombudsman. Most effective free forum for claims under ₹50 lakhs.',
      action: onPetition,
      loading: petitionLoading,
      label: 'Download Petition PDF',
      link: 'https://irdai.gov.in/web/guest/ombudsman',
      linkLabel: 'Find Ombudsman Office',
      step: 3,
    },
    {
      title: 'Consumer Forum Complaint',
      desc: 'Complaint under the Consumer Protection Act 2019. Can award compensation beyond the claim amount.',
      action: onConsumer,
      loading: consumerLoading,
      label: 'Download Complaint',
      link: 'https://edaakhil.nic.in/',
      linkLabel: 'File Online (e-Daakhil)',
      step: 4,
    },
  ];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
      {docs.map((doc, i) => (
        <div key={i} style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: 10, padding: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: '0.35rem' }}>
            <span style={{ background: 'var(--primary-color)18', color: 'var(--primary-color)', fontSize: '0.7rem', fontWeight: 700, padding: '0.1rem 0.5rem', borderRadius: 10 }}>
              Step {doc.step}
            </span>
            <span style={{ fontWeight: 600, fontSize: '0.88rem' }}>{doc.title}</span>
          </div>
          <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '0.85rem', lineHeight: 1.5 }}>{doc.desc}</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
            <button className="btn-primary" style={_docBtnStyle} onClick={doc.action} disabled={doc.loading || !sessionId}>
              {doc.loading
                ? <><Loader2 size={13} style={{ animation: 'spin 1s linear infinite' }} /> Generating…</>
                : <><Download size={13} /> {doc.label}</>}
            </button>
            {doc.link && (
              <a href={doc.link} target="_blank" rel="noopener noreferrer" style={{ ..._extLinkStyle, justifyContent: 'center' }}>
                <ExternalLink size={12} /> {doc.linkLabel}
              </a>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Analysis Tabs ────────────────────────────────────────────────────────────
const _tabs = [
  { id: 'roadmap', label: 'Your Roadmap', icon: ListChecks },
  { id: 'irdai',   label: 'IRDAI Laws',   icon: ShieldAlert },
  { id: 'cases',   label: 'Court Cases',  icon: Gavel },
];

function AnalysisTabs({ analysis, sessionId, escalationState, onResolve, onNeedHelp, onNextStep, onHelpSend, helpChats, onGroEmail, groEmailLoading, onIgms, igmsLoading, onConsumer, consumerLoading, onPetition, petitionLoading }) {
  const [activeTab, setActiveTab] = useState('roadmap');

  return (
    <div>
      {/* Tab bar */}
      <div style={{ display: 'flex', gap: '0.35rem', marginBottom: '1.25rem', overflowX: 'auto', paddingBottom: '2px' }}>
        {_tabs.map(tab => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex', alignItems: 'center', gap: 6,
                padding: '0.45rem 0.9rem', borderRadius: 20, border: 'none', cursor: 'pointer',
                fontSize: '0.82rem', fontWeight: active ? 600 : 500, whiteSpace: 'nowrap',
                background: active ? 'var(--primary-color)' : 'var(--bg-secondary)',
                color: active ? '#fff' : 'var(--text-secondary)',
                transition: 'all 0.2s',
                outline: active ? 'none' : '1px solid var(--border-color)',
              }}
            >
              <Icon size={14} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab content */}
      <div className="card">
        {activeTab === 'roadmap' && (
          <RoadmapTab
            plan={analysis.action_plan}
            escalationState={escalationState}
            onResolve={onResolve}
            onNeedHelp={onNeedHelp}
            onNextStep={onNextStep}
            onHelpSend={onHelpSend}
            helpChats={helpChats}
            sessionId={sessionId}
            onGroEmail={onGroEmail}   groEmailLoading={groEmailLoading}
            onIgms={onIgms}           igmsLoading={igmsLoading}
            onConsumer={onConsumer}   consumerLoading={consumerLoading}
            onPetition={onPetition}   petitionLoading={petitionLoading}
          />
        )}
        {activeTab === 'irdai' && (
          <>
            <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.95rem', fontWeight: 700 }}>
              <ShieldAlert size={17} color="var(--primary-color)" /> IRDAI Regulations That Protect You
            </h3>
            <LegalBackingCard regulations={analysis.regulations} />
          </>
        )}
        {activeTab === 'cases' && (
          <>
            <h3 style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.95rem', fontWeight: 700 }}>
              <Gavel size={17} color={_PREC} /> Legal Precedents in Your Favour
            </h3>
            <LegalPrecedentsCard precedentsData={analysis.legal_precedents} />
          </>
        )}
      </div>
    </div>
  );
}

// ─── Dispute Progress Dashboard ───────────────────────────────────────────────
function DisputeDashboard({ analysis, escalationState, sessionStartTime }) {
  const score = analysis?.case_strength?.score ?? null;
  const scoreColor = score === null ? 'var(--text-secondary)' : score >= 61 ? 'var(--success-color)' : score >= 31 ? 'var(--warning-color)' : 'var(--danger-color)';

  const msElapsed = Date.now() - sessionStartTime;
  const daysActive = Math.max(1, Math.round(msElapsed / (1000 * 60 * 60 * 24)));

  const steps = analysis?.action_plan?.escalation_path ?? [];
  const stepsCompleted = steps.filter(s => ['resolved', 'escalated'].includes(escalationState.stepStatuses?.[s.step])).length;
  const currentStepName = steps.find(s => s.step === escalationState.activeStep)?.action ?? 'Not started';

  const stats = [
    { icon: TrendingUp,  label: 'Case Strength', value: score !== null ? `${score}/100` : '—', color: scoreColor },
    { icon: Clock,       label: 'Current Stage',  value: currentStepName,                       color: 'var(--primary-color)' },
    { icon: CheckSquare, label: 'Steps Done',     value: `${stepsCompleted} of ${steps.length}`, color: 'var(--success-color)' },
    { icon: Calendar,    label: 'Days Active',    value: `${daysActive} day${daysActive !== 1 ? 's' : ''}`, color: 'var(--text-secondary)' },
  ];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(155px, 1fr))', gap: '0.75rem', marginBottom: '1.25rem' }}>
      {stats.map((s, i) => {
        const Icon = s.icon;
        return (
          <div key={i} style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: 10, padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{ width: 34, height: 34, borderRadius: 8, background: s.color + '18', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
              <Icon size={16} color={s.color} />
            </div>
            <div>
              <p style={{ fontSize: '0.68rem', color: 'var(--text-secondary)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '0.1rem' }}>{s.label}</p>
              <p style={{ fontSize: '0.88rem', fontWeight: 700, color: s.color, lineHeight: 1.2 }}>{s.value}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Payment Modal ────────────────────────────────────────────────────────────
const WHAT_YOU_GET = [
  {
    title: 'Step-by-step Escalation Roadmap',
    desc: 'A personalised 4-stage action plan — GRO complaint → IGMS portal → Insurance Ombudsman → Consumer Court — so you always know your next move.',
  },
  {
    title: 'IRDAI Regulations That Support You',
    desc: 'Exact IRDAI circulars, master circulars, and guidelines relevant to your rejection category, cited with regulation numbers so you can quote them directly.',
  },
  {
    title: 'Real Court Judgments in Your Favour',
    desc: 'Actual High Court & Supreme Court precedents where policyholders won similar cases — with case names, years, and citations you can reference.',
  },
  {
    title: 'Ready-to-send Legal Documents',
    desc: 'Pre-drafted GRO complaint email, IGMS complaint, Ombudsman petition PDF, and Consumer Court complaint — all generated with your case details filled in.',
  },
  {
    title: 'Inline Expert Guidance at Every Stage',
    desc: 'A built-in assistant at each escalation step answers your specific questions — what to attach, how to word your complaint, what deadlines to watch.',
  },
];

function WhatYouGetPanel() {
  const [open, setOpen] = useState(false);
  return (
    <div style={{ marginBottom: '1.25rem' }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          background: 'var(--bg-secondary, #f5f3ff)', border: '1px solid var(--primary-color)',
          borderRadius: open ? '0.5rem 0.5rem 0 0' : '0.5rem',
          padding: '0.6rem 0.9rem', cursor: 'pointer', color: 'var(--primary-color)',
          fontWeight: 600, fontSize: '0.82rem', transition: 'border-radius 0.15s',
        }}
      >
        <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <Info size={14} /> Know what you are paying for
        </span>
        <ChevronDown size={14} style={{ transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }} />
      </button>
      {open && (
        <div style={{
          border: '1px solid var(--primary-color)', borderTop: 'none',
          borderRadius: '0 0 0.5rem 0.5rem',
          background: '#fff', padding: '0.75rem 0.9rem',
          display: 'flex', flexDirection: 'column', gap: '0.65rem',
        }}>
          {WHAT_YOU_GET.map((item) => (
            <div key={item.title} style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start' }}>
              <span style={{ fontSize: '0.65rem', color: 'var(--primary-color)', marginTop: '0.28rem', flexShrink: 0, lineHeight: 1 }}>●</span>
              <div>
                <p style={{ margin: 0, fontWeight: 600, fontSize: '0.78rem', color: 'var(--text-primary)' }}>{item.title}</p>
                <p style={{ margin: '0.1rem 0 0', fontSize: '0.73rem', color: 'var(--text-secondary)', lineHeight: 1.45 }}>{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function PaymentModal({ isOpen, onClose, plan, onPaymentSuccess }) {
  const [loading, setLoading] = useState(false);
  if (!isOpen) return null;
  const price = plan === 'ai' ? '499' : '999';
  const title = plan === 'ai' ? 'AI Assistance' : 'Human Support';
  const handlePay = () => {
    setLoading(true);
    setTimeout(() => { setLoading(false); onPaymentSuccess(); onClose(); }, 1500);
  };
  return (
    <div className="modal-backdrop" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="modal-container" style={{ maxWidth: 420 }}>
        <div className="modal-header">
          <h3>Secure Payment</h3>
          <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)' }}><X size={20} /></button>
        </div>
        <div style={{ padding: '1.5rem' }}>
          <div style={{ textAlign: 'center', marginBottom: '1.25rem' }}>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.25rem' }}>Selected Plan</p>
            <h4 style={{ fontSize: '1.25rem', fontWeight: 700 }}>{title}</h4>
            <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--primary-color)', marginTop: '0.5rem' }}>₹{price}</div>
          </div>
          <WhatYouGetPanel />
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <label className="label-text" style={{ fontSize: '0.75rem' }}>CARDHOLDER NAME</label>
              <input type="text" className="input-field" placeholder="John Doe" style={{ height: '2.75rem', marginTop: '0.25rem' }} />
            </div>
            <div>
              <label className="label-text" style={{ fontSize: '0.75rem' }}>CARD NUMBER</label>
              <div style={{ position: 'relative' }}>
                <input type="text" className="input-field" placeholder="0000 0000 0000 0000" style={{ height: '2.75rem', marginTop: '0.25rem', paddingLeft: '2.5rem' }} />
                <CreditCard size={18} color="var(--text-secondary)" style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-20%)' }} />
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div>
                <label className="label-text" style={{ fontSize: '0.75rem' }}>EXPIRY</label>
                <input type="text" className="input-field" placeholder="MM/YY" style={{ height: '2.75rem', marginTop: '0.25rem' }} />
              </div>
              <div>
                <label className="label-text" style={{ fontSize: '0.75rem' }}>CVV</label>
                <div style={{ position: 'relative' }}>
                  <input type="password" className="input-field" placeholder="•••" style={{ height: '2.75rem', marginTop: '0.25rem' }} />
                  <Lock size={16} color="var(--text-secondary)" style={{ position: 'absolute', right: '0.75rem', top: '50%', transform: 'translateY(-20%)' }} />
                </div>
              </div>
            </div>
            <button className="btn-primary" style={{ width: '100%', height: '3.25rem', marginTop: '1rem', fontSize: '1rem' }} onClick={handlePay} disabled={loading}>
              {loading ? <Loader2 size={20} style={{ animation: 'spin 1s linear infinite' }} /> : `Pay ₹${price}`}
            </button>
            <p style={{ textAlign: 'center', fontSize: '0.7rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4 }}>
              <Lock size={12} /> SSL Secure 256-bit Encryption
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────
export default function Dispute({ isAuthenticated }) {
  const [stage, setStage]                   = useState('idle');
  const [sessionId, setSessionId]           = useState(null);
  const [messages, setMessages]             = useState([]);
  const [inputValue, setInputValue]         = useState('');
  const [isTyping, setIsTyping]             = useState(false);
  const [analysis, setAnalysis]             = useState(null);
  const [error, setError]                   = useState(null);
  const [petitionLoading, setPetitionLoading]   = useState(false);
  const [groEmailLoading, setGroEmailLoading]   = useState(false);
  const [igmsLoading, setIgmsLoading]           = useState(false);
  const [consumerLoading, setConsumerLoading]   = useState(false);
  const [paymentStatus, setPaymentStatus]       = useState(null);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);
  const [selectedPlan, setSelectedPlan]         = useState(null);

  // New state
  const [escalationState, setEscalationState] = useState({ activeStep: 1, stepStatuses: {} });
  const [helpChats, setHelpChats]             = useState({});
  const [attachedFiles, setAttachedFiles]     = useState([]);
  const [sessionStartTime]                    = useState(() => Date.now());

  // Refs
  const chatContainerRef = useRef(null);   // scroll fix — container only
  const fileInputRef     = useRef(null);
  const inputRef         = useRef(null);

  // Auto-scroll chat container (not the page)
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  // Focus input when intake starts
  useEffect(() => {
    if (stage === 'intake') inputRef.current?.focus();
  }, [stage]);

  // Initialise escalation state when analysis arrives
  useEffect(() => {
    const path = analysis?.action_plan?.escalation_path;
    if (path && path.length > 0) {
      const statuses = {};
      path.forEach((s, i) => { statuses[s.step] = i === 0 ? 'active' : 'pending'; });
      setEscalationState({ activeStep: path[0].step, stepStatuses: statuses });
    }
  }, [analysis]);

  // ── Session ────────────────────────────────────────────────────────────────
  const startSession = async () => {
    setError(null);
    setStage('intake');
    setIsTyping(true);
    try {
      const res  = await fetch(`${API}/dispute/start`, { method: 'POST' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed to start session');
      setSessionId(data.session_id);
      setMessages([{ role: 'bot', content: data.message }]);
    } catch (e) {
      setError(e.message);
      setStage('idle');
    } finally {
      setIsTyping(false);
    }
  };

  // ── Send chat message ──────────────────────────────────────────────────────
  const sendMessage = async () => {
    const text = inputValue.trim();
    if (!text || isTyping || stage === 'analyzing') return;
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    setInputValue('');
    setIsTyping(true);
    try {
      const res  = await fetch(`${API}/dispute/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Backend error');
      if (data.stage === 'analyzing') { setStage('analyzing'); setMessages(prev => [...prev, { role: 'bot', content: data.reply }]); }
      if (data.stage === 'complete')  { setAnalysis(data.analysis); setStage('complete'); setMessages(prev => [...prev, { role: 'bot', content: data.reply }]); }
      if (data.stage === 'intake')    { setMessages(prev => [...prev, { role: 'bot', content: data.reply }]); }
    } catch (e) {
      setMessages(prev => [...prev, { role: 'bot', content: `Sorry, I ran into a problem: ${e.message}. Please try again.` }]);
    } finally {
      setIsTyping(false);
      if (stage !== 'complete') inputRef.current?.focus();
    }
  };

  const handleKeyDown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); } };

  // ── File attachment ────────────────────────────────────────────────────────
  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !sessionId) return;
    e.target.value = '';

    // Prompt user for doc type via a simple inline approach — we'll default smartly
    const name = file.name.toLowerCase();
    const docType =
      name.includes('reject') ? 'rejection_letter' :
      name.includes('schedule') ? 'policy_schedule' :
      name.includes('wording') || name.includes('word') ? 'policy_wording' :
      'rejection_letter'; // default

    const fileEntry = { name: file.name, size: file.size, docType, status: 'uploading', extractedChars: 0 };
    setAttachedFiles(prev => [...prev, fileEntry]);

    try {
      const fd = new FormData();
      fd.append('session_id', sessionId);
      fd.append('doc_type', docType);
      fd.append('file', file);
      const res  = await fetch(`${API}/dispute/upload-doc`, { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Upload failed');
      setAttachedFiles(prev => prev.map(f => f.name === file.name ? { ...f, status: 'done', extractedChars: data.extracted_chars } : f));
      setMessages(prev => [...prev, {
        role: 'bot',
        content: `📎 Got it — I've read your **${docType.replace(/_/g, ' ')}** (${data.extracted_chars.toLocaleString()} characters extracted). The analysis will now be grounded in your actual document.`,
      }]);
    } catch (err) {
      setAttachedFiles(prev => prev.map(f => f.name === file.name ? { ...f, status: 'error' } : f));
      setMessages(prev => [...prev, { role: 'bot', content: `Could not read the uploaded file: ${err.message}` }]);
    }
  };

  const removeFile = (name) => setAttachedFiles(prev => prev.filter(f => f.name !== name));

  // ── Document downloads ─────────────────────────────────────────────────────
  const downloadDocument = async (endpoint, filename, setLoading) => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const res = await fetch(`${API}${endpoint}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      });
      if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'PDF generation failed'); }
      const blob = await res.blob();
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement('a'); a.href = url; a.download = filename; a.click();
      URL.revokeObjectURL(url);
    } catch (e) { alert(`Could not generate document: ${e.message}`); }
    finally { setLoading(false); }
  };

  const downloadPetition = () => downloadDocument('/dispute/petition', 'ombudsman_petition.pdf', setPetitionLoading);

  // ── Escalation handlers ────────────────────────────────────────────────────
  // Resolve = mark done, show thank-you — does NOT auto-advance to next step
  const handleResolve = useCallback((stepNum) => {
    setEscalationState(prev => ({
      ...prev,
      stepStatuses: { ...prev.stepStatuses, [stepNum]: 'resolved' },
    }));
  }, []);

  const handleNeedHelp = useCallback((stepNum, stepTitle) => {
    setEscalationState(prev => ({ ...prev, stepStatuses: { ...prev.stepStatuses, [stepNum]: 'helping' } }));
    setHelpChats(prev => ({
      ...prev,
      [stepNum]: prev[stepNum] ?? {
        messages: [{ role: 'bot', content: `I'm here to help with Step ${stepNum}: ${stepTitle}. What do you need guidance on?` }],
        loading: false,
      },
    }));
  }, []);

  const handleNextStep = useCallback((stepNum) => {
    setEscalationState(prev => {
      const currentStatus = prev.stepStatuses[stepNum];
      const newStatuses = {
        ...prev.stepStatuses,
        // Keep 'resolved' (✓) intact — only flip active/helping to 'escalated' (→)
        [stepNum]: currentStatus === 'resolved' ? 'resolved' : 'escalated',
      };
      const nextStep = stepNum + 1;
      if (newStatuses[nextStep] === 'pending') newStatuses[nextStep] = 'active';
      return { activeStep: nextStep, stepStatuses: newStatuses };
    });
  }, []);

  const handleHelpSend = useCallback(async (stepNum, stepTitle, message) => {
    setHelpChats(prev => ({
      ...prev,
      [stepNum]: { ...prev[stepNum], messages: [...(prev[stepNum]?.messages ?? []), { role: 'user', content: message }], loading: true },
    }));
    try {
      const res  = await fetch(`${API}/dispute/stage-help`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, step_number: stepNum, step_title: stepTitle, user_message: message }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Help failed');
      setHelpChats(prev => ({
        ...prev,
        [stepNum]: { ...prev[stepNum], messages: [...prev[stepNum].messages, { role: 'bot', content: data.reply }], loading: false },
      }));
    } catch (e) {
      setHelpChats(prev => ({
        ...prev,
        [stepNum]: { ...prev[stepNum], messages: [...prev[stepNum].messages, { role: 'bot', content: `Sorry, I couldn't fetch guidance: ${e.message}` }], loading: false },
      }));
    }
  }, [sessionId]);

  const resetAll = () => {
    setStage('idle'); setSessionId(null); setMessages([]); setInputValue('');
    setIsTyping(false); setAnalysis(null); setError(null);
    setPaymentStatus(null); setPaymentModalOpen(false); setSelectedPlan(null);
    setEscalationState({ activeStep: 1, stepStatuses: {} });
    setHelpChats({}); setAttachedFiles([]);
  };

  const progressLabel =
    stage === 'intake'    ? 'Gathering case details' :
    stage === 'analyzing' ? 'Analyzing your case…'   :
    stage === 'complete'  ? 'Analysis complete'       : '';

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="container" style={{ marginTop: '2rem', paddingBottom: '4rem' }}>
      <h1 className="heading-lg" style={{ marginBottom: '0.5rem', textAlign: 'center' }}>Fight Claim Rejection</h1>

      {/* ── IDLE hero ──────────────────────────────────────────────────── */}
      {stage === 'idle' && (
        <div style={{
          position: 'relative', display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center', textAlign: 'center',
          minHeight: 'calc(100vh - 220px)', padding: '0 1rem', overflow: 'hidden',
        }}>
          <div style={{ position: 'absolute', inset: 0, zIndex: 0, background: 'radial-gradient(ellipse 60% 45% at 50% 45%, rgba(16,185,129,0.10) 0%, transparent 70%)', pointerEvents: 'none' }} />

          <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', zIndex: 0, pointerEvents: 'none', opacity: 0.18 }} xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <circle cx="5%" cy="18%" r="80" fill="none" stroke="var(--primary-color)" strokeWidth="1" strokeDasharray="6 8" />
            <circle cx="5%" cy="18%" r="120" fill="none" stroke="var(--primary-color)" strokeWidth="0.7" strokeDasharray="3 12" />
            {[0,1,2,3,4,5].map(i => <circle key={i} cx={`${82 + (i % 3) * 5}%`} cy={`${8 + Math.floor(i/3) * 6}%`} r="3" fill="var(--primary-color)" />)}
            <polygon points="40,520 90,420 140,520" fill="none" stroke="var(--primary-color)" strokeWidth="1" strokeDasharray="5 7" />
            <circle cx="95%" cy="85%" r="110" fill="none" stroke="var(--primary-color)" strokeWidth="0.8" strokeDasharray="4 10" />
            <circle cx="95%" cy="85%" r="65" fill="none" stroke="var(--primary-color)" strokeWidth="0.6" strokeDasharray="2 8" />
            <line x1="0%" y1="50%" x2="20%" y2="50%" stroke="var(--primary-color)" strokeWidth="0.7" strokeDasharray="4 6" />
            <line x1="80%" y1="50%" x2="100%" y2="50%" stroke="var(--primary-color)" strokeWidth="0.7" strokeDasharray="4 6" />
            <line x1="45%" y1="6%" x2="55%" y2="6%" stroke="var(--primary-color)" strokeWidth="1" />
            <line x1="50%" y1="6%" x2="50%" y2="12%" stroke="var(--primary-color)" strokeWidth="1" />
            <circle cx="45%" cy="13%" r="8" fill="none" stroke="var(--primary-color)" strokeWidth="0.9" />
            <circle cx="55%" cy="13%" r="8" fill="none" stroke="var(--primary-color)" strokeWidth="0.9" />
          </svg>

          <div style={{ position: 'relative', zIndex: 1, marginBottom: '1.5rem' }}>
            <div style={{ width: 88, height: 88, borderRadius: '50%', background: 'radial-gradient(circle, rgba(16,185,129,0.18) 0%, rgba(16,185,129,0.06) 70%)', border: '2px solid rgba(16,185,129,0.4)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 0 32px rgba(16,185,129,0.25)' }}>
              <Scale size={44} color="var(--primary-color)" />
            </div>
          </div>
          <p style={{ position: 'relative', zIndex: 1, fontSize: '1.15rem', fontWeight: 400, color: 'var(--text-primary)', marginBottom: 0, maxWidth: 480, lineHeight: 1.5 }}>
            Your claim was rejected.
          </p>
          <p style={{ position: 'relative', zIndex: 1, fontSize: '1.15rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '1.75rem', maxWidth: 480 }}>
            You have options.
          </p>
          <div style={{ position: 'relative', zIndex: 1, width: 200, height: 2, marginBottom: '1.75rem', background: 'linear-gradient(90deg, transparent, var(--primary-color), transparent)', borderRadius: 2 }} />

          <div style={{ position: 'relative', zIndex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.7rem 2.5rem', marginBottom: '2.25rem', maxWidth: 540, background: 'rgba(16,185,129,0.04)', border: '1px solid rgba(16,185,129,0.15)', borderRadius: 12, padding: '1.1rem 1.75rem' }}>
            {['Case strength score', 'Live IRDAI regulation search', 'Court precedents in your favour', 'Bidirectional escalation roadmap', 'Upload your policy & rejection letter', 'Personalised petition PDF'].map(f => (
              <div key={f} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.9rem', color: 'var(--text-secondary)', textAlign: 'left' }}>
                <CheckCircle size={14} color="var(--primary-color)" style={{ flexShrink: 0 }} />
                <span>{f}</span>
              </div>
            ))}
          </div>

          {error && <p style={{ position: 'relative', zIndex: 1, color: 'var(--danger-color)', marginBottom: '1rem', fontSize: '0.9rem' }}>{error}</p>}
          <button className="btn-primary" style={{ position: 'relative', zIndex: 1, padding: '0.9rem 2.75rem', fontSize: '1rem', boxShadow: '0 0 24px rgba(16,185,129,0.3)' }} onClick={startSession}>
            Start — Tell Us What Happened
          </button>
        </div>
      )}

      {/* ── CHAT WINDOW ──────────────────────────────────────────────────── */}
      {(stage === 'intake' || stage === 'analyzing' || stage === 'complete') && (
        <div style={{ maxWidth: 720, margin: '0 auto' }}>

          {progressLabel && (
            <div style={{ marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: 8 }}>
              {stage === 'analyzing' && <Loader2 size={14} color="var(--primary-color)" style={{ animation: 'spin 1s linear infinite' }} />}
              {stage === 'complete'  && <CheckCircle size={14} color="var(--success-color)" />}
              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 500 }}>{progressLabel}</span>
            </div>
          )}

          {/* Chat bubble area — ref on container, NOT scrollIntoView */}
          <div
            ref={chatContainerRef}
            style={{ border: '1px solid var(--border-color)', borderRadius: 12, background: 'var(--bg-secondary)', maxHeight: 380, overflowY: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.65rem', marginBottom: '0.6rem' }}
          >
            {messages.map((msg, i) => (
              <div key={i} style={{ display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
                <div style={{ maxWidth: '82%', background: msg.role === 'user' ? 'var(--primary-color)' : 'var(--bg-primary)', color: msg.role === 'user' ? '#fff' : 'var(--text-primary)', border: msg.role === 'bot' ? '1px solid var(--border-color)' : 'none', padding: '0.6rem 0.9rem', borderRadius: msg.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px', fontSize: '0.88rem', lineHeight: 1.55, whiteSpace: 'pre-wrap' }}>
                  {msg.role === 'bot' ? <BotText text={msg.content} /> : msg.content}
                </div>
              </div>
            ))}
            {isTyping && (
              <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
                <div style={{ background: 'var(--bg-primary)', border: '1px solid var(--border-color)', padding: '0.55rem 0.85rem', borderRadius: '18px 18px 18px 4px', display: 'flex', alignItems: 'center', gap: 5 }}>
                  {[0,1,2].map(d => <div key={d} style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--text-secondary)', animation: `bounce 1.2s ${d * 0.2}s infinite` }} />)}
                </div>
              </div>
            )}
          </div>

          {/* File chips */}
          {attachedFiles.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.4rem' }}>
              {attachedFiles.map(f => (
                <div key={f.name} style={{ display: 'flex', alignItems: 'center', gap: 5, background: f.status === 'error' ? 'var(--danger-color)15' : f.status === 'done' ? 'var(--success-color)15' : 'var(--primary-color)15', border: `1px solid ${f.status === 'error' ? 'var(--danger-color)' : f.status === 'done' ? 'var(--success-color)' : 'var(--primary-color)'}44`, borderRadius: 20, padding: '0.2rem 0.6rem', fontSize: '0.75rem', fontWeight: 500, color: 'var(--text-primary)' }}>
                  {f.status === 'uploading' ? <Loader2 size={11} style={{ animation: 'spin 1s linear infinite' }} /> : f.status === 'done' ? <CheckCircle size={11} color="var(--success-color)" /> : <XCircle size={11} color="var(--danger-color)" />}
                  <span>{f.name}</span>
                  <span style={{ color: 'var(--text-secondary)', fontSize: '0.68rem' }}>({f.docType.replace(/_/g,' ')})</span>
                  <button onClick={() => removeFile(f.name)} style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 0, display: 'flex', color: 'var(--text-secondary)' }}><X size={11} /></button>
                </div>
              ))}
            </div>
          )}

          {/* Input row */}
          {stage !== 'complete' && (
            <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'flex-end' }}>
              {/* Paperclip */}
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={!sessionId}
                title="Attach policy or rejection letter PDF"
                style={{ height: '2.6rem', width: '2.6rem', borderRadius: 8, border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: sessionId ? 'pointer' : 'not-allowed', color: 'var(--text-secondary)', flexShrink: 0 }}
              >
                <Paperclip size={16} />
              </button>
              <input ref={fileInputRef} type="file" accept=".pdf" style={{ display: 'none' }} onChange={handleFileSelect} />

              <textarea
                ref={inputRef}
                className="input-field"
                rows={2}
                value={inputValue}
                onChange={e => setInputValue(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={stage === 'analyzing' ? 'Analysis in progress…' : 'Describe your situation, or add missing details…'}
                disabled={isTyping || stage === 'analyzing'}
                style={{ flex: 1, resize: 'none', fontSize: '0.88rem', lineHeight: 1.5 }}
              />
              <button
                className="btn-primary"
                onClick={sendMessage}
                disabled={isTyping || !inputValue.trim() || stage === 'analyzing'}
                style={{ height: '2.6rem', padding: '0 1rem', display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}
              >
                {isTyping ? <Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> : <Send size={16} />}
              </button>
            </div>
          )}

          {stage === 'complete' && (
            <p className="text-sm" style={{ color: 'var(--text-secondary)', textAlign: 'center', marginBottom: '0.5rem' }}>
              Analysis complete — your results are below.
            </p>
          )}
        </div>
      )}

      {/* ── ANALYSIS RESULTS ──────────────────────────────────────────────── */}
      {stage === 'complete' && analysis && (
        <div style={{ maxWidth: 720, margin: '1.25rem auto 0' }}>

          {/* Dashboard */}
          <DisputeDashboard
            analysis={analysis}
            escalationState={escalationState}
            sessionStartTime={sessionStartTime}
          />

          {/* Case strength header — always visible */}
          <CaseStrengthCard strength={analysis.case_strength} />

          {/* Payment gate */}
          {!paymentStatus && (
            <div style={{ marginBottom: '1.5rem' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem' }}>
                <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', border: '1px solid var(--primary-color)44', background: 'linear-gradient(180deg, var(--bg-card) 0%, var(--primary-color)05 100%)' }}>
                  <div style={{ width: 48, height: 48, borderRadius: 12, background: 'var(--primary-color)22', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1rem' }}>
                    <Cpu size={24} color="var(--primary-color)" />
                  </div>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '0.5rem' }}>AI Assistance</h3>
                  <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem', minHeight: '3rem' }}>
                    Full IRDAI regulation backing, court precedents, interactive escalation roadmap, and all 4 petition PDFs.
                  </p>
                  <button className="btn-primary" style={{ width: '100%', padding: '0.75rem' }} onClick={() => { setSelectedPlan('ai'); setPaymentModalOpen(true); }}>
                    Pay ₹499 to unlock
                  </button>
                </div>
                <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', border: '1px solid var(--primary-color)44', background: 'linear-gradient(180deg, var(--bg-card) 0%, var(--primary-color)05 100%)' }}>
                  <div style={{ width: 48, height: 48, borderRadius: 12, background: 'var(--primary-color)22', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1rem' }}>
                    <UserCheck size={24} color="var(--primary-color)" />
                  </div>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: '0.5rem' }}>Human Support</h3>
                  <p className="text-sm" style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem', minHeight: '3rem' }}>
                    Direct call with an insurance expert to manage your case end-to-end.
                  </p>
                  <button className="btn-primary" style={{ width: '100%', padding: '0.75rem' }} onClick={() => { setSelectedPlan('human'); setPaymentModalOpen(true); }}>
                    Pay ₹999 to unlock
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Unlocked content */}
          {paymentStatus && (
            <>
              <div style={{ background: 'var(--success-color)15', color: 'var(--success-color)', padding: '0.6rem 0.9rem', borderRadius: 8, marginBottom: '1.25rem', display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.88rem', fontWeight: 500 }}>
                <CheckCircle size={16} /> Payment Successful — Full analysis unlocked.
              </div>

              <AnalysisTabs
                analysis={analysis}
                sessionId={sessionId}
                escalationState={escalationState}
                onResolve={handleResolve}
                onNeedHelp={handleNeedHelp}
                onNextStep={handleNextStep}
                onHelpSend={handleHelpSend}
                helpChats={helpChats}
                onGroEmail={() => downloadDocument('/dispute/generate-gro-email', 'gro_complaint_email.pdf', setGroEmailLoading)}
                groEmailLoading={groEmailLoading}
                onIgms={() => downloadDocument('/dispute/generate-igms-complaint', 'igms_complaint.pdf', setIgmsLoading)}
                igmsLoading={igmsLoading}
                onConsumer={() => downloadDocument('/dispute/generate-consumer-complaint', 'consumer_forum_complaint.pdf', setConsumerLoading)}
                consumerLoading={consumerLoading}
                onPetition={downloadPetition}
                petitionLoading={petitionLoading}
              />

              {paymentStatus === 'human_paid' && (
                <div style={{ background: 'var(--primary-color)10', border: '1px dashed var(--primary-color)', borderRadius: 12, padding: '1.5rem', textAlign: 'center', marginTop: '1.25rem' }}>
                  <Clock size={24} color="var(--primary-color)" style={{ margin: '0 auto 0.5rem' }} />
                  <p className="text-sm" style={{ fontWeight: 600, marginBottom: '0.25rem' }}>Expert Support Activated</p>
                  <p className="text-sm" style={{ color: 'var(--text-secondary)', maxWidth: 480, margin: '0 auto' }}>
                    An insurance dispute specialist has been notified. You will receive a call on your registered number within 2 hours.
                  </p>
                </div>
              )}
            </>
          )}

          <PaymentModal
            isOpen={paymentModalOpen}
            onClose={() => setPaymentModalOpen(false)}
            plan={selectedPlan}
            onPaymentSuccess={() => setPaymentStatus(selectedPlan === 'ai' ? 'ai_paid' : 'human_paid')}
          />

          <div style={{ textAlign: 'center', marginTop: '1.5rem' }}>
            <button className="btn-outline" onClick={resetAll}>Start a New Dispute</button>
          </div>
        </div>
      )}

      <style>{`
        @keyframes spin   { to { transform: rotate(360deg); } }
        @keyframes bounce { 0%, 80%, 100% { transform: translateY(0); } 40% { transform: translateY(-6px); } }
      `}</style>
    </div>
  );
}
