import {
  Award,
  BookOpenCheck,
  Building2,
  Clock,
  TrendingDown,
  TrendingUp,
  Users,
  Wifi,
} from "lucide-react";
import type { KpisResponse } from "../types";
import { fmtDec, fmtInt, fmtPct } from "../utils";

interface KpiCardsProps {
  kpis: KpisResponse | null;
  loading: boolean;
}

export function KpiCards({ kpis, loading }: KpiCardsProps) {
  if (loading || !kpis) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {Array.from({ length: 6 }).map((_, idx) => (
          <div
            key={idx}
            className="h-32 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 animate-pulse"
          >
            <div className="h-3 w-28 bg-slate-200 dark:bg-slate-800 rounded mb-3" />
            <div className="h-7 w-36 bg-slate-200 dark:bg-slate-800 rounded mb-2" />
            <div className="h-3 w-44 bg-slate-100 dark:bg-slate-800/70 rounded" />
          </div>
        ))}
      </div>
    );
  }

  const varMat = kpis.variacao_mat_pct;
  const idebDifAno = kpis.ano_ideb_referencia !== kpis.ano;

  return (
    <div className="space-y-2.5">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <p className="text-sm font-medium text-slate-600 dark:text-slate-400">
          Recorte atual:{" "}
          <span className="font-semibold text-slate-900 dark:text-slate-100">{kpis.escopo}</span>{" "}
          • Ano <span className="font-semibold text-slate-900 dark:text-slate-100">{kpis.ano}</span>
        </p>
        {kpis.pnad_analfabetismo_15_mais !== null && (
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Analfabetismo 15+ no CE (PNAD {kpis.ano}):{" "}
            <strong className="text-slate-700 dark:text-slate-200">
              {fmtPct(kpis.pnad_analfabetismo_15_mais)}
            </strong>
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {/* Matrículas Totais */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Matrículas Totais
            </span>
            <span className="p-1.5 rounded-lg bg-teal-50 text-teal-700 dark:bg-teal-950/70 dark:text-teal-400">
              <Users className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <span className="text-2xl font-bold text-slate-900 dark:text-slate-50 tabular-nums">
              {fmtInt(kpis.mat_total)}
            </span>
            {varMat !== null && (
              <span
                className={`inline-flex items-center gap-0.5 text-xs font-medium px-1.5 py-0.5 rounded-md ${
                  varMat >= 0
                    ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300"
                    : "bg-rose-50 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300"
                }`}
              >
                {varMat >= 0 ? (
                  <TrendingUp className="h-3 w-3" />
                ) : (
                  <TrendingDown className="h-3 w-3" />
                )}
                {varMat >= 0 ? "+" : ""}
                {fmtDec(varMat, 1)}% vs {kpis.ano - 1}
              </span>
            )}
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            Rede municipal:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.mat_rede_municipal)}</strong>
            {" • "}EJA:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.mat_eja)}</strong>
          </p>
        </div>

        {/* Escolas Ativas */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Escolas Ativas
            </span>
            <span className="p-1.5 rounded-lg bg-blue-50 text-blue-700 dark:bg-blue-950/70 dark:text-blue-400">
              <Building2 className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2">
            <span className="text-2xl font-bold text-slate-900 dark:text-slate-50 tabular-nums">
              {fmtInt(kpis.escolas_ativas)}
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            Mun: <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.escolas_municipais)}</strong>
            {" • "}Est: <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.escolas_estaduais)}</strong>
            {" • "}Priv: <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.escolas_privadas)}</strong>
          </p>
        </div>

        {/* IDEB Médio */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              IDEB Médio {idebDifAno ? `(Ref. ${kpis.ano_ideb_referencia})` : `(${kpis.ano})`}
            </span>
            <span className="p-1.5 rounded-lg bg-amber-50 text-amber-700 dark:bg-amber-950/70 dark:text-amber-400">
              <Award className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-lg bg-slate-50 dark:bg-slate-800/80 py-1.5 px-1">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Iniciais</div>
              <div className="text-lg font-bold text-teal-700 dark:text-teal-400 tabular-nums">
                {fmtDec(kpis.ideb_anos_iniciais, 2)}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 dark:bg-slate-800/80 py-1.5 px-1">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Finais</div>
              <div className="text-lg font-bold text-blue-700 dark:text-blue-400 tabular-nums">
                {fmtDec(kpis.ideb_anos_finais, 2)}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 dark:bg-slate-800/80 py-1.5 px-1">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Médio</div>
              <div className="text-lg font-bold text-amber-700 dark:text-amber-400 tabular-nums">
                {fmtDec(kpis.ideb_ensino_medio, 2)}
              </div>
            </div>
          </div>
        </div>

        {/* Tempo Integral */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Tempo Integral
            </span>
            <span className="p-1.5 rounded-lg bg-indigo-50 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-400">
              <Clock className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2">
            <span className="text-2xl font-bold text-slate-900 dark:text-slate-50 tabular-nums">
              {fmtPct(kpis.pct_tempo_integral)}
            </span>
          </div>
          <div className="mt-2.5 w-full bg-slate-100 dark:bg-slate-800 rounded-full h-1.5 overflow-hidden">
            <div
              className="bg-indigo-600 dark:bg-indigo-400 h-1.5 rounded-full transition-all"
              style={{ width: `${Math.min(100, Math.max(0, kpis.pct_tempo_integral ?? 0))}%` }}
            />
          </div>
        </div>

        {/* Banda Larga */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Internet Banda Larga
            </span>
            <span className="p-1.5 rounded-lg bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-400">
              <Wifi className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2">
            <span className="text-2xl font-bold text-slate-900 dark:text-slate-50 tabular-nums">
              {fmtPct(kpis.pct_internet_banda_larga)}
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            Água potável:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtPct(kpis.pct_agua_potavel)}</strong>
            {" • "}Lab. info:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtPct(kpis.pct_laboratorio_info)}</strong>
          </p>
        </div>

        {/* Cobertura & População */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Cobertura 0 a 17 anos
            </span>
            <span className="p-1.5 rounded-lg bg-violet-50 text-violet-700 dark:bg-violet-950/70 dark:text-violet-400">
              <BookOpenCheck className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2">
            <span className="text-2xl font-bold text-slate-900 dark:text-slate-50 tabular-nums">
              {fmtPct(kpis.taxa_cobertura_0_a_17)}
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            Pop. Censo 2022:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.populacao_censo2022)}</strong>
            {" • "}0-17:{" "}
            <strong className="text-slate-700 dark:text-slate-200">{fmtInt(kpis.populacao_0_a_17)}</strong>
          </p>
        </div>
      </div>
    </div>
  );
}
