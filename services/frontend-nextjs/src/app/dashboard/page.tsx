"use client";

import { BarChart3, RefreshCw, Trophy } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface RunRecord {
  run_id: string;
  strategy: string;
  n: number;
  q: number;
  m: number;
  backend: string;
  success: boolean;
  runtime_seconds: number;
  reward: number;
  episode: number;
}

interface StrategySummary {
  total: number;
  successes: number;
  success_rate: number;
  avg_reward: number;
}

interface Summary {
  total_runs: number;
  by_strategy: Record<string, StrategySummary>;
}

interface ChartPoint {
  episode: number;
  reward: number;
  strategy: string;
}

const STRATEGY_COLORS: Record<string, string> = {
  random: "#8b5cf6",
  grid: "#f7c948",
  rule_based: "#39d3a2",
  bandit: "#b83272",
};

const TABLE_HEADINGS = ["ID", "Strategy", "n", "q", "Backend", "Result", "Runtime", "Reward"] as const;

export default function DashboardPage() {
  const [runs, setRuns] = useState<RunRecord[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const chartData = useMemo<ChartPoint[]>(
    () =>
      runs.map((run) => ({
        episode: run.episode,
        reward: run.reward,
        strategy: run.strategy,
      })),
    [runs],
  );

  const recentRuns = useMemo(() => runs.slice(-20).reverse(), [runs]);

  const fetchData = async () => {
    setIsRefreshing(true);
    try {
      const [runsResponse, summaryResponse] = await Promise.all([
        fetch("/api/experiments/runs?limit=200"),
        fetch("/api/experiments/summary"),
      ]);
      setRuns(await runsResponse.json());
      setSummary(await summaryResponse.json());
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-5">
      <header className="app-glass flex flex-col gap-4 rounded-[8px] p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-[7px] bg-[#2b1635] text-[#f7c948]">
            <BarChart3 size={21} />
          </div>
          <div>
            <h1 className="font-display text-xl font-black uppercase text-[#2b1635]">
              Experiment Lab
            </h1>
            <p className="text-sm font-semibold text-[#6f3c66]">
              Lattice reduction runs, rewards, and policy outcomes
            </p>
          </div>
        </div>
        <button
          onClick={fetchData}
          disabled={isRefreshing}
          className="flex items-center justify-center gap-2 rounded-[7px] bg-[#2b1635] px-4 py-3 text-sm font-black uppercase text-[#fff7fb] shadow-[inset_0_-4px_0_rgba(255,255,255,0.14)] transition hover:bg-[#3b2148] disabled:cursor-wait disabled:opacity-70"
        >
          <RefreshCw size={17} className={isRefreshing ? "animate-spin" : undefined} />
          Refresh
        </button>
      </header>

      {summary && <SummaryGrid summary={summary} />}

      <section className="app-glass-strong rounded-[8px] p-4">
        <div className="mb-4 flex items-center gap-2 text-[#2b1635]">
          <Trophy size={18} />
          <h2 className="font-display text-sm font-black uppercase">Reward Trace</h2>
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData}>
            <CartesianGrid stroke="#7b476f" strokeDasharray="3 3" opacity={0.2} />
            <XAxis dataKey="episode" stroke="#7a4a72" tick={{ fontSize: 11 }} />
            <YAxis stroke="#7a4a72" tick={{ fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "rgba(255, 247, 251, 0.96)",
                border: "1px solid rgba(43, 22, 53, 0.16)",
                borderRadius: 8,
                color: "#2b1635",
              }}
            />
            <Legend />
            {Object.keys(STRATEGY_COLORS).map((strategy) => (
              <Line
                key={strategy}
                type="monotone"
                dataKey="reward"
                data={chartData.filter((point) => point.strategy === strategy)}
                stroke={STRATEGY_COLORS[strategy]}
                strokeWidth={3}
                dot={false}
                name={strategy}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </section>

      <RunTable runs={recentRuns} />
    </div>
  );
}

function SummaryGrid({ summary }: { summary: Summary }) {
  const entries = Object.entries(summary.by_strategy);

  return (
    <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {entries.map(([strategy, stats]) => (
        <article key={strategy} className="app-glass-strong rounded-[8px] p-4">
          <div className="mb-3 flex items-center justify-between">
            <span className="rounded-[6px] bg-[#2b1635]/8 px-2 py-1 text-[11px] font-black uppercase text-[#4e244c]">
              {strategy}
            </span>
            <span
              className="h-3 w-3 rounded-full"
              style={{ backgroundColor: STRATEGY_COLORS[strategy] ?? "#27b7d8" }}
            />
          </div>
          <p className="font-display text-3xl font-black text-[#2b1635]">
            {(stats.success_rate * 100).toFixed(0)}%
          </p>
          <p className="mt-2 text-sm font-semibold text-[#6f3c66]">
            {stats.successes}/{stats.total} success - avg reward {stats.avg_reward.toFixed(2)}
          </p>
        </article>
      ))}
    </section>
  );
}

function RunTable({ runs }: { runs: RunRecord[] }) {
  return (
    <section className="app-glass-strong overflow-hidden rounded-[8px]">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] text-sm">
          <thead className="bg-[#2b1635] text-[#ffe8f2]">
            <tr>
              {TABLE_HEADINGS.map((heading) => (
                <th key={heading} className="px-4 py-3 text-left text-[11px] font-black uppercase">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#2b1635]/10">
            {runs.map((run) => (
              <tr key={run.run_id} className="bg-white/50 transition hover:bg-white/75">
                <td className="px-4 py-3 font-mono text-xs font-bold text-[#7a4a72]">{run.run_id}</td>
                <td className="px-4 py-3">
                  <StrategyBadge strategy={run.strategy} />
                </td>
                <td className="px-4 py-3 font-semibold text-[#2b1635]">{run.n}</td>
                <td className="px-4 py-3 font-semibold text-[#2b1635]">{run.q}</td>
                <td className="px-4 py-3 font-semibold text-[#2b1635]">{run.backend}</td>
                <td className="px-4 py-3">
                  <span className={run.success ? "font-black text-[#158f70]" : "font-black text-[#c02654]"}>
                    {run.success ? "success" : "miss"}
                  </span>
                </td>
                <td className="px-4 py-3 font-semibold text-[#2b1635]">
                  {run.runtime_seconds.toFixed(3)}s
                </td>
                <td className="px-4 py-3 font-semibold text-[#2b1635]">{run.reward.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function StrategyBadge({ strategy }: { strategy: string }) {
  const color = STRATEGY_COLORS[strategy] ?? "#27b7d8";

  return (
    <span
      className="rounded-[6px] px-2 py-1 text-xs font-black"
      style={{
        backgroundColor: `${color}22`,
        color,
      }}
    >
      {strategy}
    </span>
  );
}
