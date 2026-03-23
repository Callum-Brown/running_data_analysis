import React, { useEffect, useMemo, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts';

type MeResponse = {
  athlete_id: number;
};

type MonthlyDistancePoint = {
  month: string; // YYYY-MM
  distance_km: number;
};

type MonthlyDistanceResponse = {
  points: MonthlyDistancePoint[];
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api';

async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include'
  });
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`Request failed: ${res.status} ${text}`);
  }
  return res.json() as Promise<T>;
}

export default function App() {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [points, setPoints] = useState<MonthlyDistancePoint[] | null>(null);

  useEffect(() => {
    apiFetch<MeResponse>('/me')
      .then(setMe)
      .catch(() => setMe(null));
  }, []);

  const monthlyDistanceLineData = useMemo(() => {
    if (!points) return [];
    return points.map((p) => ({ month: p.month, distance_km: p.distance_km }));
  }, [points]);

  async function connect() {
    // Navigating to backend auth endpoint will set the session cookie.
    window.location.href = `${API_BASE_URL}/auth/strava/login`;
  }

  async function syncActivities() {
    setBusy(true);
    setError(null);
    try {
      await apiFetch<{ ok: boolean }>('/activities/sync?months=24');
      const md = await apiFetch<MonthlyDistanceResponse>('/analysis/monthly-distance?months=12');
      setPoints(md.points);
    } catch (e) {
      setError((e as Error).message ?? 'Unknown error');
    } finally {
      setBusy(false);
    }
  }

  async function refreshMonthlyChart() {
    setBusy(true);
    setError(null);
    try {
      const md = await apiFetch<MonthlyDistanceResponse>('/analysis/monthly-distance?months=12');
      setPoints(md.points);
    } catch (e) {
      setError((e as Error).message ?? 'Unknown error');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ padding: 24, fontFamily: 'system-ui, -apple-system, Segoe UI, Roboto, sans-serif' }}>
      <h1 style={{ marginTop: 0 }}>Strava Analysis</h1>

      {!me ? (
        <div>
          <p>Connect your Strava account to fetch activities and compute monthly distance.</p>
          <button onClick={connect} disabled={busy}>
            Connect to Strava
          </button>
        </div>
      ) : (
        <div>
          <p>
            Connected as athlete <code>{me.athlete_id}</code>
          </p>

          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 16 }}>
            <button onClick={syncActivities} disabled={busy}>
              Sync activities
            </button>
            <button onClick={refreshMonthlyChart} disabled={busy}>
              Refresh monthly distance
            </button>
          </div>

          {error ? (
            <div style={{ color: 'crimson', marginBottom: 16 }}>
              <strong>Error:</strong> {error}
            </div>
          ) : null}

          {points ? (
            <div style={{ width: '100%', height: 360 }}>
              <ResponsiveContainer>
                <LineChart data={monthlyDistanceLineData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" />
                  <YAxis
                    tickFormatter={(v) => `${v}`}
                    label={{ value: 'Distance (km)', angle: -90, position: 'insideLeft' }}
                  />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="distance_km"
                    stroke="#2563eb"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p>Click “Sync activities” to load your monthly distance chart.</p>
          )}
        </div>
      )}
    </div>
  );
}

