import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '20s', target: 5 },
    { duration: '40s', target: 10 },
    { duration: '20s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.05'],
    http_req_duration: ['p(95)<1000'],
  },
};

const API = __ENV.API_BASE_URL || 'http://localhost:3001';

export default function () {
  const payload = JSON.stringify({ url: 'https://example.com' });
  const headers = { 'Content-Type': 'application/json' };
  const res = http.post(`${API}/api/scans`, payload, { headers });
  check(res, {
    'status is 202 or 429': (r) => r.status === 202 || r.status === 429,
  });
  sleep(1);
}
