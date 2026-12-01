import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { EvolucaoPonto, KpisResponse } from "../types";
import { fmtDec, fmtInt, fmtPct } from "../utils";

interface EvolutionChartsProps {
  serie: EvolucaoPonto[];
  kpis: KpisResponse | null;
  loading: boolean;
  darkMode: boolean;
}

export function EvolutionCharts({ serie, kpis, loading, darkMode }: EvolutionChartsProps) {
  if (loading) {
    return (
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {Array.from({ length: 4 }).map((_, idx) => (
          <div
            key={idx}
            className="h-80 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 animate-pulse"
          />
        ))}
      </div>
    );
  }

  const gridStroke = darkMode ? "#1e293b" : "#e2e8f0";
  const tickColor = darkMode ? "#94a3b8" : "#64748b";
  const tooltipStyle = darkMode
    ? {
        backgroundColor: "#0f172a",
        borderColor: "#334155",
        borderRadius: 10,
        fontSize: 12,
        color: "#f1f5f9",
      }
    : {
        backgroundColor: "#ffffff",
        borderColor: "#cbd5e1",
        borderRadius: 10,
        fontSize: 12,
        color: "#0f172a",
      };

  const etapasData = kpis
    ? [
        { etapa: "Infantil", matriculas: kpis.mat_infantil },
        { etapa: "Fundamental", matriculas: kpis.mat_fundamental },
        { etapa: "Médio", matriculas: kpis.mat_medio },
        { etapa: "Profissional", matriculas: kpis.mat_profissional },
        { etapa: "EJA", matriculas: kpis.mat_eja },
      ]
    : [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* 1. Evolução do IDEB */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Evolução do IDEB por Etapa
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Avaliação bienal (anos ímpares: 2019, 2021, 2023 e 2025)
          </p>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={serie} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey="ano" tick={{ fontSize: 12, fill: tickColor }} />
              <YAxis domain={[0, 10]} tick={{ fontSize: 12, fill: tickColor }} />
              <Tooltip
                formatter={(value: number) => fmtDec(value, 2)}
                contentStyle={tooltipStyle}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="ideb_anos_iniciais"
                name="Anos Iniciais"
                stroke="#14b8a6"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="ideb_anos_finais"
                name="Anos Finais"
                stroke="#3b82f6"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="ideb_ensino_medio"
                name="Ensino Médio"
                stroke="#f59e0b"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                connectNulls
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 2. Evolução de Tempo Integral e Banda Larga */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Tempo Integral e Internet Banda Larga (%)
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Percentual de matrículas em tempo integral e escolas conectadas
          </p>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={serie} margin={{ top: 8, right: 16, left: -8, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey="ano" tick={{ fontSize: 12, fill: tickColor }} />
              <YAxis
                domain={[0, 100]}
                tickFormatter={(v) => `${v}%`}
                tick={{ fontSize: 12, fill: tickColor }}
              />
              <Tooltip
                formatter={(value: number) => fmtPct(value)}
                contentStyle={tooltipStyle}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="pct_internet_banda_larga"
                name="Internet Banda Larga (%)"
                stroke="#10b981"
                strokeWidth={2.5}
                dot={{ r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="pct_tempo_integral"
                name="Tempo Integral (%)"
                stroke="#818cf8"
                strokeWidth={2.5}
                dot={{ r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="pct_laboratorio_info"
                name="Lab. Informática (%)"
                stroke="#94a3b8"
                strokeWidth={1.8}
                strokeDasharray="4 4"
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 3. Evolução de Matrículas */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Evolução de Matrículas (Total vs Rede Municipal)
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Série histórica do Censo Escolar (escolas ativas)
          </p>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={serie} margin={{ top: 8, right: 16, left: 4, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey="ano" tick={{ fontSize: 12, fill: tickColor }} />
              <YAxis
                tickFormatter={(v) =>
                  v >= 1_000_000
                    ? `${(v / 1_000_000).toFixed(1)}M`
                    : v >= 1_000
                    ? `${Math.round(v / 1_000)}k`
                    : String(v)
                }
                tick={{ fontSize: 12, fill: tickColor }}
              />
              <Tooltip
                formatter={(value: number) => fmtInt(value)}
                contentStyle={tooltipStyle}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Area
                type="monotone"
                dataKey="mat_total"
                name="Matrículas Totais"
                stroke="#14b8a6"
                fill={darkMode ? "#134e4a" : "#ccfbf1"}
                fillOpacity={darkMode ? 0.45 : 0.7}
                strokeWidth={2.2}
              />
              <Area
                type="monotone"
                dataKey="mat_rede_municipal"
                name="Rede Municipal"
                stroke="#3b82f6"
                fill={darkMode ? "#1e3a8a" : "#dbeafe"}
                fillOpacity={darkMode ? 0.45 : 0.7}
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. Distribuição de Matrículas por Etapa no ano selecionado */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Matrículas por Etapa de Ensino {kpis ? `(${kpis.ano})` : ""}
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Distribuição atual no recorte filtrado
          </p>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={etapasData} margin={{ top: 8, right: 16, left: 4, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey="etapa" tick={{ fontSize: 12, fill: tickColor }} />
              <YAxis
                tickFormatter={(v) =>
                  v >= 1_000_000
                    ? `${(v / 1_000_000).toFixed(1)}M`
                    : v >= 1_000
                    ? `${Math.round(v / 1_000)}k`
                    : String(v)
                }
                tick={{ fontSize: 12, fill: tickColor }}
              />
              <Tooltip
                formatter={(value: number) => fmtInt(value)}
                contentStyle={tooltipStyle}
              />
              <Bar dataKey="matriculas" name="Matrículas" fill="#14b8a6" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
