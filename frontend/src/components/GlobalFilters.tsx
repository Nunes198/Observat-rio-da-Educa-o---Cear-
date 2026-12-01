import { useMemo, useState } from "react";
import { Calendar, Filter, MapPin, Search, X } from "lucide-react";
import type { CredeOption, MunicipioOption } from "../types";

interface GlobalFiltersProps {
  anos: number[];
  credes: CredeOption[];
  municipios: MunicipioOption[];
  ano: number | undefined;
  credeCodigo: number | null;
  idMunicipio: string | null;
  onChangeAno: (ano: number) => void;
  onChangeCrede: (credeCodigo: number | null) => void;
  onChangeMunicipio: (idMunicipio: string | null) => void;
  onLimparFiltros: () => void;
}

export function GlobalFilters({
  anos,
  credes,
  municipios,
  ano,
  credeCodigo,
  idMunicipio,
  onChangeAno,
  onChangeCrede,
  onChangeMunicipio,
  onLimparFiltros,
}: GlobalFiltersProps) {
  const [buscaMun, setBuscaMun] = useState("");
  const [aberto, setAberto] = useState(false);

  const municipioAtual = useMemo(
    () => municipios.find((m) => m.id_municipio === idMunicipio) || null,
    [municipios, idMunicipio]
  );

  const municipiosFiltrados = useMemo(() => {
    const base =
      credeCodigo !== null
        ? municipios.filter((m) => m.crede_codigo === credeCodigo)
        : municipios;
    const termo = buscaMun.trim().toLowerCase();
    if (!termo) return base.slice(0, 60);
    return base
      .filter(
        (m) =>
          m.nome_municipio.toLowerCase().includes(termo) ||
          m.id_municipio.includes(termo)
      )
      .slice(0, 60);
  }, [municipios, credeCodigo, buscaMun]);

  const temFiltroRegional = credeCodigo !== null || idMunicipio !== null;

  return (
    <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-xs transition-colors">
      <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
        {/* Ano */}
        <div className="md:col-span-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1.5">
            <Calendar className="h-3.5 w-3.5" />
            Ano
          </label>
          <select
            value={ano ?? ""}
            onChange={(e) => onChangeAno(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
          >
            {anos.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>

        {/* CREDE / SEFOR */}
        <div className="md:col-span-4">
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1.5">
            <Filter className="h-3.5 w-3.5" />
            CREDE / SEFOR
          </label>
          <select
            value={credeCodigo === null ? "" : String(credeCodigo)}
            onChange={(e) => {
              const v = e.target.value;
              onChangeCrede(v === "" ? null : Number(v));
              onChangeMunicipio(null);
              setBuscaMun("");
            }}
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
          >
            <option value="">Todas as CREDEs (Todo o Ceará)</option>
            {credes.map((c) => (
              <option key={c.crede_codigo} value={c.crede_codigo}>
                {c.crede_nome} ({c.qtd_municipios} mun.)
              </option>
            ))}
          </select>
        </div>

        {/* Município com busca */}
        <div className="md:col-span-4 relative">
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1.5">
            <MapPin className="h-3.5 w-3.5" />
            Município (com busca)
          </label>
          <div className="relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={aberto ? buscaMun : municipioAtual ? municipioAtual.nome_municipio : buscaMun}
              onFocus={() => {
                setAberto(true);
                setBuscaMun("");
              }}
              onBlur={() => {
                setTimeout(() => setAberto(false), 180);
              }}
              onChange={(e) => {
                setBuscaMun(e.target.value);
                setAberto(true);
              }}
              placeholder="Buscar município (ex: Pedra Branca, Sobral...)"
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-9 pr-8 py-2 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
            />
            {municipioAtual && (
              <button
                type="button"
                onClick={() => {
                  onChangeMunicipio(null);
                  setBuscaMun("");
                }}
                title="Limpar município"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {aberto && (
            <div className="absolute z-40 mt-1 w-full max-h-64 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-lg">
              <button
                type="button"
                onMouseDown={() => {
                  onChangeMunicipio(null);
                  setBuscaMun("");
                  setAberto(false);
                }}
                className="w-full text-left px-3 py-2 text-sm text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700/70 border-b border-slate-100 dark:border-slate-700 cursor-pointer"
              >
                Todos os municípios {credeCodigo !== null ? "da CREDE" : "do Ceará"}
              </button>
              {municipiosFiltrados.length === 0 ? (
                <div className="px-3 py-3 text-sm text-slate-400">
                  Nenhum município encontrado.
                </div>
              ) : (
                municipiosFiltrados.map((m) => (
                  <button
                    key={m.id_municipio}
                    type="button"
                    onMouseDown={() => {
                      onChangeMunicipio(m.id_municipio);
                      setBuscaMun("");
                      setAberto(false);
                    }}
                    className={`w-full text-left px-3 py-2 text-sm hover:bg-teal-50 dark:hover:bg-teal-950/60 flex items-center justify-between cursor-pointer ${
                      m.id_municipio === idMunicipio
                        ? "bg-teal-50 dark:bg-teal-950/80 text-teal-800 dark:text-teal-300 font-medium"
                        : "text-slate-800 dark:text-slate-200"
                    }`}
                  >
                    <span>{m.nome_municipio}</span>
                    <span className="text-xs text-slate-400">{m.crede_nome}</span>
                  </button>
                ))
              )}
            </div>
          )}
        </div>

        {/* Botão limpar */}
        <div className="md:col-span-2 flex justify-end">
          <button
            type="button"
            onClick={() => {
              setBuscaMun("");
              onLimparFiltros();
            }}
            disabled={!temFiltroRegional}
            className="w-full md:w-auto px-3 py-2 rounded-lg text-sm font-medium border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition cursor-pointer"
          >
            Limpar recorte
          </button>
        </div>
      </div>
    </section>
  );
}
