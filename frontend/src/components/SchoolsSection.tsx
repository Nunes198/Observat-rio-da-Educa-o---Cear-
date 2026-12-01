import { BookOpen, Building2, Check, Droplets, Laptop, Minus, Search, Wifi } from "lucide-react";
import type { EscolasResponse, MunicipioOption } from "../types";
import { fmtInt, fmtPct } from "../utils";

interface SchoolsSectionProps {
  idMunicipio: string | null;
  municipios: MunicipioOption[];
  escolasData: EscolasResponse | null;
  loading: boolean;
  rede: string;
  localizacao: string;
  busca: string;
  onChangeRede: (v: string) => void;
  onChangeLocalizacao: (v: string) => void;
  onChangeBusca: (v: string) => void;
  onEscolherMunicipio: (idMunicipio: string) => void;
}

function InfraBadge({ valor, label }: { valor: number | null; label: string }) {
  if (valor === 1) {
    return (
      <span
        title={`${label}: Sim`}
        className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 text-[11px] font-medium"
      >
        <Check className="h-3 w-3" />
        {label}
      </span>
    );
  }
  if (valor === 0) {
    return (
      <span
        title={`${label}: Não`}
        className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 text-[11px]"
      >
        <Minus className="h-3 w-3" />
        {label}
      </span>
    );
  }
  return null;
}

export function SchoolsSection({
  idMunicipio,
  municipios,
  escolasData,
  loading,
  rede,
  localizacao,
  busca,
  onChangeRede,
  onChangeLocalizacao,
  onChangeBusca,
  onEscolherMunicipio,
}: SchoolsSectionProps) {
  if (!idMunicipio) {
    const destaques = ["2304400", "2312908", "2307304", "2310506", "2303709"]
      .map((id) => municipios.find((m) => m.id_municipio === id))
      .filter(Boolean) as MunicipioOption[];

    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center shadow-xs space-y-4">
        <div className="mx-auto h-12 w-12 rounded-xl bg-teal-50 dark:bg-teal-950/70 text-teal-700 dark:text-teal-400 flex items-center justify-center">
          <Building2 className="h-6 w-6" />
        </div>
        <div>
          <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
            Selecione um município para explorar as escolas
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Use o filtro global de Município no topo da página ou escolha um atalho abaixo:
          </p>
        </div>
        <div className="flex flex-wrap justify-center gap-2 pt-1">
          {destaques.map((m) => (
            <button
              key={m.id_municipio}
              type="button"
              onClick={() => onEscolherMunicipio(m.id_municipio)}
              className="px-3.5 py-2 rounded-lg text-sm font-medium border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-teal-50 dark:hover:bg-teal-950/70 hover:border-teal-300 dark:hover:border-teal-700 hover:text-teal-800 dark:hover:text-teal-300 transition cursor-pointer"
            >
              {m.nome_municipio}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-xs space-y-4">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
            Escolas Ativas - {escolasData?.nome_municipio ?? "..."} ({escolasData?.ano ?? ""})
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {escolasData?.crede_nome} • Dados individuais do Censo Escolar (dim_escola + fato_censo_escola)
          </p>
        </div>

        {/* Filtros de rede, localização e busca */}
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={rede}
            onChange={(e) => onChangeRede(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="">Todas as redes</option>
            {(escolasData?.redes_disponiveis ?? []).map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>

          <select
            value={localizacao}
            onChange={(e) => onChangeLocalizacao(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="">Urbana e Rural</option>
            {(escolasData?.localizacoes_disponiveis ?? []).map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>

          <div className="relative">
            <Search className="h-3.5 w-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={busca}
              onChange={(e) => onChangeBusca(e.target.value)}
              placeholder="Buscar escola ou código INEP..."
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-8 pr-3 py-1.5 text-xs text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 w-56 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
            />
          </div>
        </div>
      </div>

      {/* Resumo das escolas filtradas */}
      {escolasData && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 bg-slate-50 dark:bg-slate-800/60 rounded-lg p-3 border border-slate-100 dark:border-slate-800 text-xs tabular-nums">
          <div>
            <div className="text-slate-500 dark:text-slate-400">Escolas</div>
            <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
              {fmtInt(escolasData.resumo.total_escolas)}
            </div>
          </div>
          <div>
            <div className="text-slate-500 dark:text-slate-400">Matrículas</div>
            <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
              {fmtInt(escolasData.resumo.total_matriculas)}
            </div>
          </div>
          <div>
            <div className="text-slate-500 dark:text-slate-400">Docentes</div>
            <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
              {fmtInt(escolasData.resumo.total_docentes)}
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            <Wifi className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
            <div>
              <div className="text-slate-500 dark:text-slate-400">Internet</div>
              <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
                {fmtPct(escolasData.resumo.pct_internet)}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            <Laptop className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
            <div>
              <div className="text-slate-500 dark:text-slate-400">Lab. Info / Biblio.</div>
              <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
                {fmtPct(escolasData.resumo.pct_lab_info)} / {fmtPct(escolasData.resumo.pct_biblioteca)}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tabela de Escolas */}
      {loading ? (
        <div className="h-64 rounded-lg bg-slate-100 dark:bg-slate-800 animate-pulse" />
      ) : (
        <div className="overflow-x-auto max-h-[520px] overflow-y-auto border border-slate-200 dark:border-slate-800 rounded-lg">
          <table className="min-w-full text-xs border-collapse">
            <thead className="sticky top-0 bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 z-10">
              <tr>
                <th className="py-2.5 px-3 text-left font-semibold">Escola / INEP</th>
                <th className="py-2.5 px-2.5 text-left font-semibold">Rede</th>
                <th className="py-2.5 px-2.5 text-left font-semibold">Local</th>
                <th className="py-2.5 px-2.5 text-right font-semibold">Matrículas</th>
                <th className="py-2.5 px-2.5 text-right font-semibold">Integral</th>
                <th className="py-2.5 px-2.5 text-right font-semibold">Docentes</th>
                <th className="py-2.5 px-3 text-left font-semibold">
                  <span className="inline-flex items-center gap-1">
                    <Droplets className="h-3 w-3" />
                    <BookOpen className="h-3 w-3" />
                    Infraestrutura
                  </span>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 tabular-nums">
              {(escolasData?.escolas ?? []).length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Nenhuma escola encontrada com os filtros atuais.
                  </td>
                </tr>
              ) : (
                (escolasData?.escolas ?? []).map((esc) => (
                  <tr key={esc.id_escola} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-slate-800 dark:text-slate-100">
                        {esc.nome_escola}
                      </div>
                      <div className="text-[11px] text-slate-400">INEP {esc.id_escola}</div>
                    </td>
                    <td className="py-2.5 px-2.5">
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-[11px] font-medium ${
                          esc.dependencia_adm === "Municipal"
                            ? "bg-teal-50 text-teal-800 dark:bg-teal-950/70 dark:text-teal-300"
                            : esc.dependencia_adm === "Estadual"
                            ? "bg-blue-50 text-blue-800 dark:bg-blue-950/70 dark:text-blue-300"
                            : esc.dependencia_adm === "Privada"
                            ? "bg-amber-50 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300"
                            : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                        }`}
                      >
                        {esc.dependencia_adm}
                      </span>
                    </td>
                    <td className="py-2.5 px-2.5 text-slate-600 dark:text-slate-300">
                      {esc.localizacao}
                    </td>
                    <td className="py-2.5 px-2.5 text-right font-semibold text-slate-900 dark:text-slate-100">
                      {fmtInt(esc.mat_total)}
                    </td>
                    <td className="py-2.5 px-2.5 text-right text-slate-600 dark:text-slate-300">
                      {fmtInt(esc.mat_tempo_integral)}
                    </td>
                    <td className="py-2.5 px-2.5 text-right text-slate-600 dark:text-slate-300">
                      {fmtInt(esc.qtd_docentes)}
                    </td>
                    <td className="py-2.5 px-3">
                      <div className="flex flex-wrap gap-1">
                        <InfraBadge valor={esc.in_internet_banda_larga} label="Internet" />
                        <InfraBadge valor={esc.in_agua_potavel} label="Água" />
                        <InfraBadge valor={esc.in_laboratorio_info} label="Lab. Info" />
                        <InfraBadge valor={esc.in_biblioteca} label="Biblio." />
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
