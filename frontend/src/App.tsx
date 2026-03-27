import React, { useEffect, useMemo, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Bar,
  BarChart,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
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

type SummaryResponse = {
  months: number;
  total_distance_km: number;
  total_elapsed_hours: number;
  total_elevation_gain_m: number;
  total_activities: number;
  best_distance_km: number;
  best_elevation_gain_m: number;
  types: Record<string, { count: number; distance_km: number }>;
};

type WeeklyDistancePoint = {
  week: string; // YYYY-MM-DD (week start)
  distance_km: number;
};

type WeeklyDistanceResponse = {
  points: WeeklyDistancePoint[];
};

type MonthlyElevationPoint = {
  month: string; // YYYY-MM
  elevation_gain_m: number;
};

type MonthlyElevationResponse = {
  points: MonthlyElevationPoint[];
};

type MonthlyDistanceByTypePoint = {
  month: string;
  distances: Record<string, number>;
};

type MonthlyDistanceByTypeResponse = {
  types: string[];
  points: MonthlyDistanceByTypePoint[];
};

type TopActivity = {
  id: number;
  name: string | null;
  type: string | null;
  date: string | null;
  distance_km: number;
  elevation_gain_m: number;
  pace_s_per_km: number | null;
};

type TopActivitiesResponse = {
  activities: TopActivity[];
};

type DistanceElevationScatterPoint = {
  x_distance_km: number;
  y_elevation_gain_m: number;
  type: string;
};

type DistanceElevationScatterResponse = {
  points: DistanceElevationScatterPoint[];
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

  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [weeklyPoints, setWeeklyPoints] = useState<WeeklyDistancePoint[] | null>(null);
  const [elevationPoints, setElevationPoints] = useState<MonthlyElevationPoint[] | null>(null);
  const [distanceByType, setDistanceByType] = useState<MonthlyDistanceByTypeResponse | null>(null);
  const [scatterPoints, setScatterPoints] = useState<DistanceElevationScatterPoint[] | null>(null);
  const [topActivities, setTopActivities] = useState<TopActivity[] | null>(null);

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
      await loadDashboard();
    } catch (e) {
      setError((e as Error).message ?? 'Unknown error');
    } finally {
      setBusy(false);
    }
  }

  async function loadDashboard() {
    // Load all dashboard datasets concurrently.
    const [
      md,
      sum,
      wd,
      elev,
      distByType,
      scatter,
      top
    ] = await Promise.all([
      apiFetch<MonthlyDistanceResponse>('/analysis/monthly-distance?months=12'),
      apiFetch<SummaryResponse>('/analysis/summary?months=12'),
      apiFetch<WeeklyDistanceResponse>('/analysis/weekly-distance?weeks=26'),
      apiFetch<MonthlyElevationResponse>('/analysis/monthly-elevation-gain?months=12'),
      apiFetch<MonthlyDistanceByTypeResponse>('/analysis/monthly-distance-by-type?months=12&top_types=4'),
      apiFetch<DistanceElevationScatterResponse>('/analysis/distance-elevation-scatter?months=12&min_distance_km=1'),
      apiFetch<TopActivitiesResponse>('/analysis/top-activities?months=12&limit=6')
    ]);

    setPoints(md.points);
    setSummary(sum);
    setWeeklyPoints(wd.points);
    setElevationPoints(elev.points);
    setDistanceByType(distByType);
    setScatterPoints(scatter.points);
    setTopActivities(top.activities);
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
            <button
              onClick={() => {
                setBusy(true);
                setError(null);
                loadDashboard()
                  .catch((e) => setError((e as Error).message ?? 'Unknown error'))
                  .finally(() => setBusy(false));
              }}
              disabled={busy}
            >
              Load dashboard
            </button>
          </div>

          {error ? (
            <div style={{ color: 'crimson', marginBottom: 16 }}>
              <strong>Error:</strong> {error}
            </div>
          ) : null}

          {!summary || !points || !weeklyPoints || !elevationPoints || !distanceByType || !scatterPoints || !topActivities ? (
            <p>Click “Sync activities” to load your dashboard.</p>
          ) : (
            <div style={{ display: 'grid', gap: 20 }}>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 12, minWidth: 190 }}>
                  <div style={{ color: '#6b7280' }}>Total distance (12m)</div>
                  <div style={{ fontWeight: 700, fontSize: 18 }}>{summary.total_distance_km} km</div>
                </div>
                <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 12, minWidth: 190 }}>
                  <div style={{ color: '#6b7280' }}>Total elevation gain (12m)</div>
                  <div style={{ fontWeight: 700, fontSize: 18 }}>{summary.total_elevation_gain_m} m</div>
                </div>
                <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 12, minWidth: 190 }}>
                  <div style={{ color: '#6b7280' }}>Activities (12m)</div>
                  <div style={{ fontWeight: 700, fontSize: 18 }}>{summary.total_activities}</div>
                </div>
                <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 12, minWidth: 190 }}>
                  <div style={{ color: '#6b7280' }}>Best distance (12m)</div>
                  <div style={{ fontWeight: 700, fontSize: 18 }}>{summary.best_distance_km} km</div>
                </div>
              </div>

              <div style={{ width: '100%', height: 320 }}>
                <h3 style={{ margin: '0 0 8px 0' }}>Monthly Distance</h3>
                <ResponsiveContainer>
                  <LineChart data={monthlyDistanceLineData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis label={{ value: 'Distance (km)', angle: -90, position: 'insideLeft' }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="distance_km" stroke="#2563eb" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div style={{ width: '100%', height: 320 }}>
                <h3 style={{ margin: '0 0 8px 0' }}>Monthly Elevation Gain</h3>
                <ResponsiveContainer>
                  <LineChart
                    data={elevationPoints.map((p) => ({ month: p.month, elevation_gain_m: p.elevation_gain_m }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis label={{ value: 'Elevation (m)', angle: -90, position: 'insideLeft' }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="elevation_gain_m" stroke="#16a34a" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div style={{ width: '100%', height: 320 }}>
                <h3 style={{ margin: '0 0 8px 0' }}>Weekly Distance (last 26 weeks)</h3>
                <ResponsiveContainer>
                  <BarChart data={weeklyPoints}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="week" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="distance_km" fill="#2563eb" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div style={{ width: '100%', height: 360 }}>
                <h3 style={{ margin: '0 0 8px 0' }}>Monthly Distance by Activity Type</h3>
                <ResponsiveContainer>
                  <BarChart
                    data={distanceByType.points.map((p) => ({
                      month: p.month,
                      ...p.distances
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    {distanceByType.types.map((t, idx) => (
                      <Bar key={t} dataKey={t} stackId="a" fill={barColor(idx)} />
                    ))}
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div style={{ width: '100%', height: 360 }}>
                <h3 style={{ margin: '0 0 8px 0' }}>Distance vs Elevation Gain (scatter)</h3>
                <ResponsiveContainer>
                  <ScatterChart>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis type="number" dataKey="x_distance_km" name="Distance (km)" />
                    <YAxis type="number" dataKey="y_elevation_gain_m" name="Elevation gain (m)" />
                    <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                    <Scatter data={scatterPoints} fill="#7c3aed" />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>

              <div>
                <h3 style={{ margin: '0 0 8px 0' }}>Top Activities (by distance, 12m)</h3>
                <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, overflow: 'hidden' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ background: '#f9fafb' }}>
                        <th style={thStyle}>Date</th>
                        <th style={thStyle}>Activity</th>
                        <th style={thStyle}>Type</th>
                        <th style={thStyle}>Distance</th>
                        <th style={thStyle}>Elevation</th>
                        <th style={thStyle}>Pace</th>
                      </tr>
                    </thead>
                    <tbody>
                      {topActivities.map((a) => (
                        <tr key={a.id}>
                          <td style={tdStyle}>{a.date ?? ''}</td>
                          <td style={tdStyle}>
                            {a.name ?? '(untitled)'}
                          </td>
                          <td style={tdStyle}>{a.type ?? ''}</td>
                          <td style={tdStyle}>{a.distance_km} km</td>
                          <td style={tdStyle}>{a.elevation_gain_m} m</td>
                          <td style={tdStyle}>{a.pace_s_per_km ? `${formatPace(a.pace_s_per_km)}` : ''}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function barColor(idx: number) {
  const colors = ['#2563eb', '#16a34a', '#f59e0b', '#ef4444', '#7c3aed', '#06b6d4'];
  return colors[idx % colors.length];
}

function formatPace(paceSecPerKm: number) {
  const totalSeconds = Math.round(paceSecPerKm);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, '0')}/km`;
}

const thStyle: React.CSSProperties = {
  textAlign: 'left',
  padding: '10px 12px',
  fontWeight: 700,
  fontSize: 13
};

const tdStyle: React.CSSProperties = {
  padding: '10px 12px',
  borderTop: '1px solid #f3f4f6',
  fontSize: 13
};

