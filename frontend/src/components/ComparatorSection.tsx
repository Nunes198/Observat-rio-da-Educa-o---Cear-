import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowDown, ArrowUp, ArrowUpDown, Plus, Search, X } from "lucide-react";
import type { CompararResponse, CredeOption, ItemComparacao, MunicipioOption } from "../types";
import { CORES_COMPARACAO, fmtDec, fmtInt, fmtPct } from "../utils";

type GrupoGrafico = "ideb" | "infra" | "inep" | "matriculas";
type SortCol =
  | "nome"
  | "populacao_censo2022"
  | "mat_total"
  | "escolas_ativas"
  | "ideb_anos_iniciais"
  | "ideb_anos_finais"
  | "ideb_ensino_medio"
  | "pct_tempo_integral"
  | "pct_internet_banda_larga"
  | "taxa_abandono_medio"
  | "taxa_distorcao_idade_serie";

interface ComparatorSectionProps {
  modo: "municipio" | "crede";
  idsSelecionados: string[];
  comparacao: CompararResponse | null;
  municipios: MunicipioOption[];
  credes: CredeOption[];
  loading: boolean;
  darkMode: boolean;
  onChangeModo: (modo: "municipio" | "crede") => void;
  onChangeIds: (ids: string[]) => void;
  onSelecionarMunicipioGlobal: (idMunicipio: string) => void;
}

export function ComparatorSection({
  modo,
  idsSelecionados,
  comparacao,
  municipios,
  credes,
  loading,
  darkMode,
  onChangeModo,
  onChangeIds,
  onSelecionarMunicipioGlobal,
}: ComparatorSectionProps) {
  const [grupoGrafico, setGrupoGrafico] = useState<GrupoGrafico>("ideb");
  const [buscaAdd, setBuscaAdd] = useState("");
  const [buscaRanking, setBuscaRanking] = useState("");
  const [sortCol, setSortCol] = useState<SortCol>("ideb_anos_iniciais");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [pagina, setPagina] = useState(1);
  const porPagina = 20;

  const itens = comparacao?.itens ?? [];
  const ranking = comparacao?.ranking ?? [];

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

  const opcoesAdicao = useMemo(() => {
    const termo = buscaAdd.trim().toLowerCase();
    if (modo === "municipio") {
      return municipios
        .filter((m) => !idsSelecionados.includes(m.id_municipio))
        .filter(
          (m) =>
            !termo ||
            m.nome_municipio.toLowerCase().includes(termo) ||
            (m.crede_nome || "").toLowerCase().includes(termo)
        )
        .slice(0, 12)
        .map((m) => ({
          id: m.id_municipio,
          label: m.nome_municipio,
          sub: m.crede_nome || "",
        }));
    }
    return credes
      .filter((c) => !idsSelecionados.includes(String(c.crede_codigo)))
      .filter(
        (c) =>
          !termo ||
          c.crede_nome.toLowerCase().includes(termo) ||
          (c.macrorregiao || "").toLowerCase().includes(termo)
      )
      .slice(0, 12)
      .map((c) => ({
        id: String(c.crede_codigo),
        label: c.crede_nome,
        sub: c.macrorregiao || "",
      }));
  }, [modo, municipios, credes, idsSelecionados, buscaAdd]);

  const dadosGrafico = useMemo(() => {
    if (itens.length === 0) return [];
    if (grupoGrafico === "ideb") {
      const metricas = [
        { key: "ideb_anos_iniciais", label: "IDEB Iniciais" },
        { key: "ideb_anos_finais", label: "IDEB Finais" },
        { key: "ideb_ensino_medio", label: "IDEB Médio" },
      ] as const;
      return metricas.map((m) => {
        const row: Record<string, string | number | null> = { indicador: m.label };
        itens.forEach((it) => {
          row[it.id] = it[m.key];
        });
        return row;
      });
    }
    if (grupoGrafico === "infra") {
      const metricas = [
        { key: "pct_tempo_integral", label: "Tempo Integral (%)" },
        { key: "pct_internet_banda_larga", label: "Banda Larga (%)" },
        { key: "pct_agua_potavel", label: "Água Potável (%)" },
        { key: "pct_laboratorio_info", label: "Lab. Info (%)" },
      ] as const;
      return metricas.map((m) => {
        const row: Record<string, string | number | null> = { indicador: m.label };
        itens.forEach((it) => {
          row[it.id] = it[m.key];
        });
        return row;
      });
    }
    if (grupoGrafico === "inep") {
      const metricas = [
        { key: "taxa_abandono_ef", label: "Abandono EF (%)" },
        { key: "taxa_abandono_medio", label: "Abandono EM (%)" },
        { key: "taxa_distorcao_ef", label: "Distorção EF (%)" },
        { key: "taxa_distorcao_idade_serie", label: "Distorção EM (%)" },
      ] as const;
      return metricas.map((m) => {
        const row: Record<string, string | number | null> = { indicador: m.label };
        itens.forEach((it) => {
          row[it.id] = it[m.key];
        });
        return row;
      });
    }
    const metricas = [
      { key: "mat_infantil", label: "Infantil" },
      { key: "mat_fundamental", label: "Fundamental" },
      { key: "mat_medio", label: "Médio" },
      { key: "mat_profissional", label: "Profissional" },
      { key: "mat_eja", label: "EJA" },
    ] as const;
    return metricas.map((m) => {
      const row: Record<string, string | number | null> = { indicador: m.label };
      itens.forEach((it) => {
        row[it.id] = it[m.key];
      });
      return row;
    });
  }, [itens, grupoGrafico]);

  const rankingFiltradoOrdenado = useMemo(() => {
    const termo = buscaRanking.trim().toLowerCase();
    const filtrados = ranking.filter(
      (r) =>
        !termo ||
        r.nome.toLowerCase().includes(termo) ||
        (r.crede_nome || "").toLowerCase().includes(termo) ||
        (r.macrorregiao || "").toLowerCase().includes(termo)
    );
    return [...filtrados].sort((a, b) => {
      const va = a[sortCol];
      const vb = b[sortCol];
      if (va === null || va === undefined) return 1;
      if (vb === null || vb === undefined) return -1;
      if (typeof va === "string" && typeof vb === "string") {
        return sortDir === "asc" ? va.localeCompare(vb, "pt-BR") : vb.localeCompare(va, "pt-BR");
      }
      const na = Number(va);
      const nb = Number(vb);
      return sortDir === "asc" ? na - nb : nb - na;
    });
  }, [ranking, buscaRanking, sortCol, sortDir]);

  const totalPaginas = Math.max(1, Math.ceil(rankingFiltradoOrdenado.length / porPagina));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const rankingPaginado = rankingFiltradoOrdenado.slice(
    (paginaSegura - 1) * porPagina,
    paginaSegura * porPagina
  );

  function toggleSort(col: SortCol) {
    if (sortCol === col) {
      setSortDir((d) => (d === "desc" ? "asc" : "desc"));
    } else {
      setSortCol(col);
      setSortDir(col === "nome" ? "asc" : "desc");
    }
    setPagina(1);
  }

  function adicionarId(id: string) {
    if (idsSelecionados.includes(id) || idsSelecionados.length >= 5) return;
    onChangeIds([...idsSelecionados, id]);
    setBuscaAdd("");
  }

  function removerId(id: string) {
    if (idsSelecionados.length <= 2) return;
    onChangeIds(idsSelecionados.filter((x) => x !== id));
  }

  function renderSortIcon(col: SortCol) {
    if (sortCol !== col) return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />;
    return sortDir === "desc" ? (
      <ArrowDown className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" />
    ) : (
      <ArrowUp className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" />
    );
  }

  const idebRef = comparacao?.ano_ideb_referencia;
  const inepRef = comparacao?.ano_inep_referencia;
  const anoAtual = comparacao?.ano;

  return (
    <div className="space-y-6">
      {/* Cabeçalho e seletor de itens (2 a 5) */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
              Comparador Lado a Lado ({idsSelecionados.length}/5 selecionados)
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Compare de 2 a 5 {modo === "municipio" ? "municípios" : "CREDEs"} em {anoAtual ?? "-"}
              {idebRef && anoAtual && idebRef !== anoAtual ? ` • IDEB ref. ${idebRef}` : ""}
              {inepRef && anoAtual && inepRef !== anoAtual ? ` • Abandono/Distorção ref. ${inepRef}` : ""}
            </p>
          </div>

          <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-0.5 self-start">
            <button
              type="button"
              onClick={() => onChangeModo("municipio")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition cursor-pointer ${
                modo === "municipio"
                  ? "bg-white dark:bg-slate-900 text-teal-800 dark:text-teal-400 shadow-xs"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200"
              }`}
            >
              Municípios
            </button>
            <button
              type="button"
              onClick={() => onChangeModo("crede")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition cursor-pointer ${
                modo === "crede"
                  ? "bg-white dark:bg-slate-900 text-teal-800 dark:text-teal-400 shadow-xs"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200"
              }`}
            >
              CREDEs / SEFOR
            </button>
          </div>
        </div>

        {/* Chips selecionados + busca para adicionar */}
        <div className="flex flex-wrap items-center gap-2">
          {itens.map((it, idx) => (
            <span
              key={it.id}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold text-white"
              style={{ backgroundColor: CORES_COMPARACAO[idx % CORES_COMPARACAO.length] }}
            >
              {it.nome}
              <button
                type="button"
                onClick={() => removerId(it.id)}
                disabled={idsSelecionados.length <= 2}
                title={
                  idsSelecionados.length <= 2
                    ? "Mantenha pelo menos 2 itens para comparar"
                    : "Remover"
                }
                className="hover:opacity-80 disabled:opacity-35 cursor-pointer"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}

          {idsSelecionados.length < 5 && (
            <div className="relative min-w-[230px]">
              <Search className="h-3.5 w-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="text"
                value={buscaAdd}
                onChange={(e) => setBuscaAdd(e.target.value)}
                placeholder={`Adicionar ${modo === "municipio" ? "município" : "CREDE"}...`}
                className="w-full rounded-full border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-8 pr-3 py-1.5 text-xs text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
              />
              {buscaAdd.trim().length > 0 && (
                <div className="absolute z-30 mt-1 w-72 max-h-56 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-lg">
                  {opcoesAdicao.length === 0 ? (
                    <div className="px-3 py-2 text-xs text-slate-400">Sem resultados.</div>
                  ) : (
                    opcoesAdicao.map((op) => (
                      <button
                        key={op.id}
                        type="button"
                        onClick={() => adicionarId(op.id)}
                        className="w-full text-left px-3 py-2 text-xs hover:bg-teal-50 dark:hover:bg-teal-950/60 flex items-center justify-between cursor-pointer"
                      >
                        <span className="font-medium text-slate-800 dark:text-slate-200">{op.label}</span>
                        <span className="text-[11px] text-slate-400">{op.sub}</span>
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Gráfico de barras agrupadas */}
        <div className="pt-2">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Gráfico Comparativo
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  ["ideb", "IDEB"],
                  ["infra", "Tempo Integral & Infra (%)"],
                  ["inep", `Abandono & Distorção (${inepRef ?? "INEP"})`],
                  ["matriculas", "Matrículas por Etapa"],
                ] as [GrupoGrafico, string][]
              ).map(([k, label]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setGrupoGrafico(k)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition cursor-pointer ${
                    grupoGrafico === k
                      ? "bg-teal-700 dark:bg-teal-600 text-white"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="h-72">
            {loading ? (
              <div className="h-full rounded-lg bg-slate-100 dark:bg-slate-800 animate-pulse" />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dadosGrafico} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                  <XAxis dataKey="indicador" tick={{ fontSize: 12, fill: tickColor }} />
                  <YAxis
                    domain={grupoGrafico === "ideb" ? [0, 10] : undefined}
                    tick={{ fontSize: 12, fill: tickColor }}
                  />
                  <Tooltip
                    formatter={(value: number) =>
                      grupoGrafico === "matriculas"
                        ? fmtInt(value)
                        : grupoGrafico === "ideb"
                        ? fmtDec(value, 2)
                        : fmtPct(value)
                    }
                    contentStyle={tooltipStyle}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {itens.map((it, idx) => (
                    <Bar
                      key={it.id}
                      dataKey={it.id}
                      name={it.nome}
                      fill={CORES_COMPARACAO[idx % CORES_COMPARACAO.length]}
                      radius={[4, 4, 0, 0]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Tabela Comparativa Completa */}
        <div className="overflow-x-auto pt-2">
          <table className="min-w-full text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300">
                <th className="py-2.5 px-3 text-left font-semibold">Indicador</th>
                {itens.map((it, idx) => (
                  <th key={it.id} className="py-2.5 px-3 text-right font-semibold">
                    <span className="inline-flex items-center gap-1.5 justify-end">
                      <span
                        className="h-2 w-2 rounded-full inline-block"
                        style={{ backgroundColor: CORES_COMPARACAO[idx % CORES_COMPARACAO.length] }}
                      />
                      {it.nome}
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 tabular-nums">
              {[
                { label: "População (Censo 2022)", fmt: (i: ItemComparacao) => fmtInt(i.populacao_censo2022) },
                { label: "População 0 a 17 anos", fmt: (i: ItemComparacao) => fmtInt(i.populacao_0_a_17) },
                { label: "Escolas Ativas", fmt: (i: ItemComparacao) => fmtInt(i.escolas_ativas) },
                { label: "Matrículas Totais", fmt: (i: ItemComparacao) => fmtInt(i.mat_total) },
                { label: "Matrículas Rede Municipal", fmt: (i: ItemComparacao) => fmtInt(i.mat_rede_municipal) },
                { label: `IDEB Anos Iniciais (${idebRef ?? ""})`, fmt: (i: ItemComparacao) => fmtDec(i.ideb_anos_iniciais, 2) },
                { label: `IDEB Anos Finais (${idebRef ?? ""})`, fmt: (i: ItemComparacao) => fmtDec(i.ideb_anos_finais, 2) },
                { label: `IDEB Ensino Médio (${idebRef ?? ""})`, fmt: (i: ItemComparacao) => fmtDec(i.ideb_ensino_medio, 2) },
                { label: "Tempo Integral (%)", fmt: (i: ItemComparacao) => fmtPct(i.pct_tempo_integral) },
                { label: "Internet Banda Larga (%)", fmt: (i: ItemComparacao) => fmtPct(i.pct_internet_banda_larga) },
                { label: "Cobertura 0-17 anos (%)", fmt: (i: ItemComparacao) => fmtPct(i.taxa_cobertura_0_a_17) },
                { label: `Taxa de Abandono EF (${inepRef ?? ""})`, fmt: (i: ItemComparacao) => fmtPct(i.taxa_abandono_ef) },
                { label: `Taxa de Abandono EM (${inepRef ?? ""})`, fmt: (i: ItemComparacao) => fmtPct(i.taxa_abandono_medio) },
                { label: `Distorção Idade-Série EF (${inepRef ?? ""})`, fmt: (i: ItemComparacao) => fmtPct(i.taxa_distorcao_ef) },
                { label: `Distorção Idade-Série EM (${inepRef ?? ""})`, fmt: (i: ItemComparacao) => fmtPct(i.taxa_distorcao_idade_serie) },
              ].map((linha) => (
                <tr key={linha.label} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td className="py-2 px-3 font-medium text-slate-700 dark:text-slate-300">
                    {linha.label}
                  </td>
                  {itens.map((it) => (
                    <td key={it.id} className="py-2 px-3 text-right text-slate-900 dark:text-slate-100">
                      {linha.fmt(it)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Ranking Estadual Ordenável */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
              Ranking Estadual - {modo === "municipio" ? "184 Municípios" : "20 CREDEs + SEFOR"} ({anoAtual ?? "-"})
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Clique nos cabeçalhos para ordenar ou adicione diretamente ao comparador acima
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={buscaRanking}
              onChange={(e) => {
                setBuscaRanking(e.target.value);
                setPagina(1);
              }}
              placeholder="Filtrar no ranking..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-9 pr-3 py-1.5 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300">
                <th className="py-2.5 px-2.5 text-left font-semibold">#</th>
                {(
                  [
                    ["nome", modo === "municipio" ? "Município" : "CREDE", "left"],
                    ["populacao_censo2022", "Pop. 2022", "right"],
                    ["mat_total", "Matrículas", "right"],
                    ["ideb_anos_iniciais", "IDEB Ini.", "right"],
                    ["ideb_anos_finais", "IDEB Fin.", "right"],
                    ["ideb_ensino_medio", "IDEB Méd.", "right"],
                    ["pct_tempo_integral", "Integral %", "right"],
                    ["pct_internet_banda_larga", "Internet %", "right"],
                    ["taxa_abandono_medio", "Aband. EM", "right"],
                    ["taxa_distorcao_idade_serie", "Distorç. EM", "right"],
                  ] as [SortCol, string, "left" | "right"][]
                ).map(([col, label, align]) => (
                  <th
                    key={col}
                    onClick={() => toggleSort(col)}
                    className={`py-2.5 px-2.5 font-semibold cursor-pointer select-none hover:text-teal-700 dark:hover:text-teal-400 ${
                      align === "left" ? "text-left" : "text-right"
                    }`}
                  >
                    <span
                      className={`inline-flex items-center gap-1 ${
                        align === "right" ? "justify-end" : ""
                      }`}
                    >
                      {label}
                      {renderSortIcon(col)}
                    </span>
                  </th>
                ))}
                <th className="py-2.5 px-2.5 text-right font-semibold">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 tabular-nums">
              {rankingPaginado.map((r, i) => {
                const pos = (paginaSegura - 1) * porPagina + i + 1;
                const jaNoComp = idsSelecionados.includes(r.id);
                return (
                  <tr key={r.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                    <td className="py-2 px-2.5 text-slate-400 font-medium">{pos}</td>
                    <td className="py-2 px-2.5">
                      {modo === "municipio" ? (
                        <button
                          type="button"
                          onClick={() => onSelecionarMunicipioGlobal(r.id)}
                          className="font-semibold text-slate-800 dark:text-slate-100 hover:text-teal-700 dark:hover:text-teal-400 text-left cursor-pointer"
                        >
                          {r.nome}
                        </button>
                      ) : (
                        <span className="font-semibold text-slate-800 dark:text-slate-100">{r.nome}</span>
                      )}
                      {modo === "municipio" && r.crede_nome && (
                        <div className="text-[11px] text-slate-400">{r.crede_nome}</div>
                      )}
                    </td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtInt(r.populacao_censo2022)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-900 dark:text-slate-100 font-medium">{fmtInt(r.mat_total)}</td>
                    <td className="py-2 px-2.5 text-right font-semibold text-teal-700 dark:text-teal-400">{fmtDec(r.ideb_anos_iniciais, 2)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtDec(r.ideb_anos_finais, 2)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtDec(r.ideb_ensino_medio, 2)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtPct(r.pct_tempo_integral)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtPct(r.pct_internet_banda_larga)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtPct(r.taxa_abandono_medio)}</td>
                    <td className="py-2 px-2.5 text-right text-slate-700 dark:text-slate-300">{fmtPct(r.taxa_distorcao_idade_serie)}</td>
                    <td className="py-2 px-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => (jaNoComp ? removerId(r.id) : adicionarId(r.id))}
                        disabled={!jaNoComp && idsSelecionados.length >= 5}
                        className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition cursor-pointer disabled:opacity-40 ${
                          jaNoComp
                            ? "bg-teal-50 dark:bg-teal-950/70 text-teal-800 dark:text-teal-300 border border-teal-200 dark:border-teal-800"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-teal-700 dark:hover:bg-teal-600 hover:text-white"
                        }`}
                      >
                        {jaNoComp ? (
                          "Comparando"
                        ) : (
                          <>
                            <Plus className="h-3 w-3" />
                            Comparar
                          </>
                        )}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Paginação */}
        {totalPaginas > 1 && (
          <div className="flex items-center justify-between pt-2 text-xs text-slate-500 dark:text-slate-400">
            <span>
              Mostrando {(paginaSegura - 1) * porPagina + 1} a{" "}
              {Math.min(paginaSegura * porPagina, rankingFiltradoOrdenado.length)} de{" "}
              {rankingFiltradoOrdenado.length}
            </span>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setPagina((p) => Math.max(1, p - 1))}
                disabled={paginaSegura <= 1}
                className="px-2.5 py-1 rounded-md border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
              >
                Anterior
              </button>
              <span className="px-2 font-medium text-slate-700 dark:text-slate-200">
                {paginaSegura} / {totalPaginas}
              </span>
              <button
                type="button"
                onClick={() => setPagina((p) => Math.min(totalPaginas, p + 1))}
                disabled={paginaSegura >= totalPaginas}
                className="px-2.5 py-1 rounded-md border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
              >
                Próxima
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
