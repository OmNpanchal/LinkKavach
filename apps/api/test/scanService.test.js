import test from 'node:test';
import assert from 'node:assert/strict';
import { buildReport } from '../src/scanService.js';

test('buildReport includes Kavach Jaal explanation in EN/HI/GU and never claims 100% safe', () => {
  const report = buildReport({
    verdict: 'High',
    reasons: ['Kavach Jaal: credential/OTP form would send data to a different destination'],
    jaal: {
      decoy_used: true,
      decoy_note: 'Synthetic decoy values only; outbound submits were recorded and aborted.',
      destinations: [{ method: 'POST', url: 'https://evil.example/collect', host: 'evil.example', third_party: true, blocked: false }],
      third_party: [{ method: 'POST', url: 'https://evil.example/collect', host: 'evil.example', third_party: true, blocked: false }],
      blocked: [],
    },
  });

  assert.equal(report.verdict, 'High');
  assert.ok(report.jaal.summary.en.includes('evil.example'));
  assert.ok(report.jaal.summary.hi.includes('evil.example'));
  assert.ok(report.jaal.summary.gu.includes('evil.example'));
  assert.ok(report.jaal.summary.gu.includes('નકલી'));
  for (const lang of ['en', 'hi', 'gu']) {
    assert.ok(!report.summary[lang].includes('100%'));
    assert.ok(report.disclaimer[lang].includes('100%'));
  }
  assert.ok(report.disclaimer.en.includes('Never treat'));
});

test('buildReport omits jaal block when no exfiltration destination found', () => {
  const report = buildReport({ verdict: 'No obvious signs', reasons: [] });
  assert.equal(report.jaal, null);
});
