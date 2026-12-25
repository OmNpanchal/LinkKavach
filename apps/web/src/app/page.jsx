'use client';

import { useEffect, useMemo, useRef, useState } from 'react';

const PARTICLES = Array.from({ length: 28 }, (_, i) => ({
  id: i,
  left: `${(i * 37) % 100}%`,
  top: `${(i * 53 + 11) % 100}%`,
  size: 2 + (i % 4),
  dur: 8 + (i % 7) * 2,
  delay: (i % 9) * 0.7,
  hue: i % 3 === 0 ? 'violet' : i % 3 === 1 ? 'cyan' : 'blue',
}));

const API = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:3001';

const labels = {
  en: {
    title: 'LinkKavach', subtitle: 'Paste a suspicious link. Get risk signals, not a false “100% safe” claim.',
    placeholder: 'https://example.com/login', scan: 'Scan Link', scanning: 'Scanning...',
    result: 'Scan Result', reasons: 'Reasons / Evidence', checks: 'Checks',
    screenshot: 'Screenshot', jaalTitle: 'Kavach Jaal — Where would your OTP go?',
    pinTitle: 'Kavach Nishaan — Proof Pins', pinHint: 'Tap a reason to highlight its exact spot',
    onImage: 'Show on screenshot', disclaimer: 'This is a risk-signal report, not a guarantee of safety. Never treat any link as 100% safe.',
    noShot: 'No screenshot available.', lang: 'Language',
    steps: ['Queued', 'Inspecting', 'Report ready'], footer: 'Risk signals only · Never “100% safe”',
    pins: { password: 'Password field', otp: 'OTP / verification input', form_field: 'Form input (decoy target)', external_form: 'Sends to another domain', coercion: 'Pressure / urgency text' },
  },
  hi: {
    title: 'LinkKavach', subtitle: 'संदिग्ध लिंक पेस्ट करें। जोखिम संकेत देखें, “100% सुरक्षित” का झूठा दावा नहीं।',
    placeholder: 'https://example.com/login', scan: 'लिंक स्कैन करें', scanning: 'स्कैन हो रहा है...',
    result: 'स्कैन परिणाम', reasons: 'कारण / सबूत', checks: 'जांच',
    screenshot: 'स्क्रीनशॉट', jaalTitle: 'कवच जाल — आपका OTP कहाँ जाता?',
    pinTitle: 'कवच निशान — साक्ष्य चिह्न', pinHint: 'कारण पर टैप करें, स्क्रीनशॉट पर जगह दिखेगी',
    onImage: 'चित्र पर दिखाएँ', disclaimer: 'यह जोखिम-संकेत रिपोर्ट है, सुरक्षा की गारंटी नहीं। किसी भी लिंक को 100% सुरक्षित न मानें।',
    noShot: 'स्क्रीनशॉट उपलब्ध नहीं है।', lang: 'भाषा',
    steps: ['कतार में', 'जांच जारी', 'रिपोर्ट तैयार'], footer: 'केवल जोखिम संकेत · कभी “100% सुरक्षित” नहीं',
    pins: { password: 'पासवर्ड फ़ील्ड', otp: 'OTP / सत्यापन इनपुट', form_field: 'फ़ॉर्म इनपुट (नकली decoy)', external_form: 'दूसरी डोमेन पर भेजता है', coercion: 'दबाव / तत्कालता का पाठ' },
  },
  gu: {
    title: 'LinkKavach', subtitle: 'શંકાસ્પદ લિંક પેસ્ટ કરો. જોખમ સંકેતો જુઓ, “100% સુરક્ષિત” એવો ખોટો દાવો નહીં.',
    placeholder: 'https://example.com/login', scan: 'લિંક સ્કેન કરો', scanning: 'સ્કેન થઈ રહ્યું છે...',
    result: 'સ્કેન પરિણામ', reasons: 'કારણો / પુરાવા', checks: 'તપાસ',
    screenshot: 'સ્ક્રીનશોટ', jaalTitle: 'કવચ જાળ — તમારો OTP ક્યાં જાતો હતો?',
    pinTitle: 'કવચ નિશાન — પુરાવા નિશાન', pinHint: 'કારણ પર ટેપ કરો, સ્ક્રીનશોટ પર ચોક્કસ જગ્યા દેખાશે',
    onImage: 'ચિત્ર પર બતાવો', disclaimer: 'આ જોખમ-સંકેત રિપોર્ટ છે, સુરક્ષાની 100% ગેરંટી નથી. કોઈ પણ લિંકને 100% સુરક્ષિત ન માનો.',
    noShot: 'સ્ક્રીનશોટ ઉપલબ્ધ નથી.', lang: 'ભાષા',
    steps: ['કતારમાં', 'તપાસ ચાલુ', 'રિપોર્ટ તૈયાર'], footer: 'માત્ર જોખમ સંકેત · ક્યારેય “100% સુરક્ષિત” નહીં',
    pins: { password: 'પાસવર્ડ ફીલ્ડ', otp: 'OTP / ચકાસણી ઇનપુટ', form_field: 'ફોર્મ ઇનપુટ (નકલી decoy)', external_form: 'બીજી વેબસાઇટ પર મોકલે છે', coercion: 'દબાણ / તાત્કાલિક લખાણ' },
  },
};

function badgeClass(verdict) {
  if (verdict === 'High') return 'badge high';
  if (verdict === 'Medium') return 'badge medium';
  if (verdict === 'No obvious signs') return 'badge safeish';
  return 'badge neutral';
}

function pinForReason(reason) {
  const r = String(reason || '').toLowerCase();
  if (r.includes('password')) return 'password';
  if (r.includes('otp')) return 'otp';
  if (r.includes('different domain') || r.includes('external')) return 'external_form';
  if (r.includes('suspicious page text') || r.includes('keywords')) return 'coercion';
  return null;
}

function ShieldIcon() {
  return (
    <svg className="shield" viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id="sg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#60a5fa" />
          <stop offset="100%" stopColor="#2563eb" />
        </linearGradient>
      </defs>
      <path d="M24 3 42 10v13c0 11-7.5 18.5-18 22C13.5 41.5 6 34 6 23V10L24 3Z" fill="url(#sg)" />
      <path d="m16 24 5.5 5.5L33 18" fill="none" stroke="#fff" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function Home() {
  const [url, setUrl] = useState('');
  const [lang, setLang] = useState('en');
  const [scanId, setScanId] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activePin, setActivePin] = useState(null);
  const [glow, setGlow] = useState({ x: 50, y: 30 });
  const shotRef = useRef(null);
  const t = labels[lang];

  function onMouseMove(e) {
    const r = e.currentTarget.getBoundingClientRect();
    setGlow({ x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100 });
  }

  async function submit(e) {
    e.preventDefault();
    setError('');
    setData(null);
    setScanId('');
    setActivePin(null);
    setLoading(true);
    try {
      const res = await fetch(`${API}/api/scans`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || 'Failed to create scan');
      setScanId(json.scanId);
    } catch (err) {
      setError(err.message || 'Error');
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!scanId) return;
    let active = true;
    const tick = async () => {
      try {
        const res = await fetch(`${API}/api/scans/${scanId}`, { cache: 'no-store' });
        const json = await res.json();
        if (!active) return;
        setData(json);
        if (json.status === 'completed' || json.status === 'failed') {
          setLoading(false);
          return true;
        }
      } catch (err) {
        if (active) setError(err.message || 'Polling failed');
      }
      return false;
    };
    tick();
    const id = setInterval(async () => {
      const done = await tick();
      if (done) clearInterval(id);
    }, 2000);
    return () => { active = false; clearInterval(id); };
  }, [scanId]);

  const reportSummary = useMemo(() => {
    if (!data?.report?.summary) return '';
    return data.report.summary[lang] || data.report.summary.en || '';
  }, [data, lang]);

  const pins = data?.pins || [];
  const stepIndex = !data ? 0 : data.status === 'queued' ? 0 : data.status === 'processing' ? 1 : 2;

  function focusReasonPin(reason) {
    const label = pinForReason(reason);
    if (!label || !pins.some((p) => p.label === label)) return;
    setActivePin((prev) => (prev === label ? null : label));
    shotRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  return (
    <main className="page" onMouseMove={onMouseMove} style={{ '--mx': `${glow.x}%`, '--my': `${glow.y}%` }}>
      <div className="bg-art" aria-hidden="true" />
      <div className="bg-grid" aria-hidden="true" />
      <div className="bg-scanline" aria-hidden="true" />
      <div className="bg-mouse" aria-hidden="true" />
      <div className="particles" aria-hidden="true">
        {PARTICLES.map((p) => (
          <span key={p.id} className={`particle ${p.hue}`} style={{ left: p.left, top: p.top, width: p.size, height: p.size, '--dur': `${p.dur}s`, '--delay': `${p.delay}s` }} />
        ))}
      </div>
      <div className="orb orb-a" /><div className="orb orb-b" /><div className="orb orb-c" />
      <div className="vfx-ring ring-a" aria-hidden="true" />
      <div className="vfx-ring ring-b" aria-hidden="true" />

      <div className="container">
        <header className="hero card glass enter" style={{ '--d': '0ms' }}>
          <div className="hero-top">
            <span className="live-pill"><i className="live-dot" />LIVE THREAT SHIELD</span>
            <span className="hero-tag">Kavach AI · EN/HI/GU</span>
          </div>
          <div className="brand">
            <ShieldIcon />
            <div>
              <h1>{t.title}</h1>
              <p className="subtitle">{t.subtitle}</p>
            </div>
          </div>
          <div className="warn"><span className="warn-icon">!</span>{t.disclaimer}</div>
        </header>

        <section className="card glass enter" style={{ '--d': '80ms' }}>
          <div className="langs">
            <span className="muted lang-label">{t.lang}:</span>
            <div className="lang-pill">
              {['en', 'hi', 'gu'].map((l) => (
                <button key={l} type="button" className={lang === l ? 'active' : ''} onClick={() => setLang(l)}>
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          <form onSubmit={submit} className="row">
            <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder={t.placeholder} required />
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <><span className="spinner" />{t.scanning}</> : t.scan}
            </button>
          </form>
          <p className="muted api-line"><small>API: <code>{API}</code></small></p>
          {error && <p className="err-msg">{error}</p>}
          {scanId && <p className="muted id-line">Scan ID: <code>{scanId}</code></p>}

          {loading && (
            <div className="progress-wrap">
              <div className="progress-track"><div className="progress-bar" /></div>
              <div className="steps">
                {t.steps.map((s, i) => (
                  <span key={s} className={`step ${i <= stepIndex ? 'done' : ''} ${i === stepIndex ? 'now' : ''}`}>
                    <i className="dot" />{s}
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>

        {loading && !data && (
          <section className="card glass skeleton-wrap">
            <div className="skeleton s1" /><div className="skeleton s2" /><div className="skeleton s3" />
          </section>
        )}

        {data && (
          <section key={data.scanId} className={`card glass result enter ${data.verdict === 'High' ? 'risk-high' : data.verdict === 'Medium' ? 'risk-medium' : ''}`} style={{ '--d': '120ms' }}>
            <div className="result-head">
              <h2>{t.result}</h2>
              <span className={`${badgeClass(data.verdict || data.status)} pop`}>{data.verdict || data.status}</span>
            </div>
            {reportSummary && <p className="summary">{reportSummary}</p>}
            <p className="muted url-line"><small>{data.url}</small></p>

            <div className="grid">
              <div>
                <h3>{t.reasons}</h3>
                <ul className="reasons">
                  {(data.reasons || []).length
                    ? data.reasons.map((r, i) => {
                        const pin = pinForReason(r);
                        const clickable = pin && pins.some((p) => p.label === pin);
                        return (
                          <li key={i} className="reason" style={{ '--d': `${140 + i * 45}ms` }}>
                            <span>{r}</span>
                            {clickable && (
                              <button type="button" className="pin-link" onClick={() => focusReasonPin(r)} title={t.onImage}>
                                ◎ {t.onImage}
                              </button>
                            )}
                          </li>
                        );
                      })
                    : <li className="muted">No reasons yet.</li>}
                </ul>
              </div>
              <div>
                <h3>{t.checks}</h3>
                <pre>{JSON.stringify(data.checks || {}, null, 2)}</pre>
              </div>
            </div>

            <div id="shot-section" ref={shotRef} className="shot-block">
              <div className="section-head">
                <h3>{t.screenshot}</h3>
                {pins.length > 0 && <span className="hint">{t.pinHint}</span>}
              </div>
              {data.screenshot?.url ? (
                <div className="shot-wrap">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img className="shot" src={`${API}${data.screenshot.url}`} alt="Scan screenshot" />
                  {pins.map((p, i) => (
                    <div
                      key={i}
                      className={`pin ${p.label} ${activePin === p.label ? 'active' : ''} ${activePin && activePin !== p.label ? 'dim' : ''}`}
                      style={{ left: `${p.x}%`, top: `${p.y}%`, width: `${p.w}%`, height: `${p.h}%`, '--d': `${200 + i * 70}ms` }}
                      onClick={() => setActivePin((prev) => (prev === p.label ? null : p.label))}
                    >
                      <span className="pin-tag">{t.pins[p.label] || p.label}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="muted">{t.noShot}</p>
              )}
              {pins.length > 0 && (
                <div className="pin-legend">
                  {[...new Set(pins.map((p) => p.label))].map((label) => (
                    <button type="button" key={label}
                      className={`legend-chip ${activePin === label ? 'active' : ''}`}
                      onClick={() => setActivePin((prev) => (prev === label ? null : label))}>
                      <i className={`legend-dot ${label}`} />{t.pins[label] || label}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {data.jaal && (
              <div className="jaal">
                <h3>{t.jaalTitle}</h3>
                <p>{data.report?.jaal?.summary?.[lang] || data.report?.jaal?.summary?.en || data.jaal.decoy_note}</p>
                {(data.report?.jaal?.destinations || []).length > 0 && (
                  <ul>
                    {data.report.jaal.destinations.map((d, i) => (
                      <li key={i}>
                        <code>{d.method} {d.url}</code> — {d.blocked ? `BLOCKED: ${d.reason}` : d.third_party ? 'third-party destination' : 'same domain'}
                      </li>
                    ))}
                  </ul>
                )}
                <p className="muted"><small>{data.jaal.decoy_note}</small></p>
              </div>
            )}

            <p className="warn" style={{ marginTop: 16 }}>{data.report?.disclaimer?.[lang] || t.disclaimer}</p>
          </section>
        )}

        <footer className="footer">{t.footer}</footer>
      </div>
    </main>
  );
}
