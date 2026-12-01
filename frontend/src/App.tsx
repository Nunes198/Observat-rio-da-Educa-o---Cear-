import { useCallback, useEffect, useState } from "react";
import { BarChart3, Building2, Scale } from "lucide-react";
import {
  atualizarDados,
  getComparar,
  getEscolas,
  getEvolucao,
  getFiltros,
  getKpis,
  verificarNovosDados,
} from "./api";
import { ComparatorSection } from "./components/ComparatorSection";
import { EvolutionCharts } from "./components/EvolutionCharts";
import { GlobalFilters } from "./components/GlobalFilters";
import { Header } from "./components/Header";
import { KpiCards } from "./components/KpiCards";
import { ModalAtualizacao, ModalVerificacao } from "./components/Modals";
import { SchoolsSection } from "./components/SchoolsSection";
import type {
  AtualizarDadosResponse,
  CompararResponse,
  EscolasResponse,
  EvolucaoPonto,
  FiltrosResponse,
  KpisResponse,
  VerificarNovosDadosResponse,
} from "./types";

type Aba = "visao_geral" | "comparador" | "escolas";

export default function App() {
  const [aba, setAba] = useState<Aba>("visao_geral");
  const [reloadToken, setReloadToken] = useState(0);
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    return localStorage.getItem("observatorio-theme") !== "light";
  });

  // filtros globais
  const [filtros, setFiltros] = useState<FiltrosResponse | null>(null);
  const [ano, setAno] = useState<number | undefined>(undefined);
  const [credeCodigo, setCredeCodigo] = useState<number | null>(null);
  const [idMunicipio, setIdMunicipio] = useState<string | null>(null);
  const [erroApi, setErroApi] = useState<string | null>(null);

  // visão geral
  const [kpis, setKpis] = useState<KpisResponse | null>(null);
  const [serie, setSerie] = useState<EvolucaoPonto[]>([]);
  const [loadingGeral, setLoadingGeral] = useState(true);

  // comparador
  const [modoComp, setModoComp] = useState<"municipio" | "crede">("municipio");
  const [idsComp, setIdsComp] = useState<string[]>([
    "2304400", // Fortaleza
    "2312908", // Sobral
    "2307304", // Juazeiro do Norte
    "2310506", // Pedra Branca
  ]);
  const [comparacao, setComparacao] = useState<CompararResponse | null>(null);
  const [loadingComp, setLoadingComp] = useState(false);

  // escolas
  const [escolasData, setEscolasData] = useState<EscolasResponse | null>(null);
  const [loadingEscolas, setLoadingEscolas] = useState(false);
  const [redeEscola, setRedeEscola] = useState("");
  const [locEscola, setLocEscola] = useState("");
  const [buscaEscola, setBuscaEscola] = useState("");

  // modais de verificação e atualização
  const [modalVerifAberto, setModalVerifAberto] = useState(false);
  const [verificando, setVerificando] = useState(false);
  const [resVerif, setResVerif] = useState<VerificarNovosDadosResponse | null>(null);
  const [erroVerif, setErroVerif] = useState<string | null>(null);

  const [modalAtualAberto, setModalAtualAberto] = useState(false);
  const [atualizando, setAtualizando] = useState(false);
  const [resAtual, setResAtual] = useState<AtualizarDadosResponse | null>(null);
  const [erroAtual, setErroAtual] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    localStorage.setItem("observatorio-theme", darkMode ? "dark" : "light");
  }, [darkMode]);

  // 1. Carrega filtros (anos, CREDEs, 184 municípios)
  useEffect(() => {
    let ativo = true;
    getFiltros()
      .then((data) => {
        if (!ativo) return;
        setFiltros(data);
        setErroApi(null);
        setAno((prev) => (prev === undefined && data.ultimo_ano ? data.ultimo_ano : prev));
      })
      .catch((err: Error) => {
        if (!ativo) return;
        setErroApi(
          `Não foi possível conectar na API (${err.message}). Verifique se o backend FastAPI está rodando na porta 8000.`
        );
      });
    return () => {
      ativo = false;
    };
  }, [reloadToken]);

  // 2. Carrega KPIs e evolução histórica
  useEffect(() => {
    if (ano === undefined) return;
    let ativo = true;
    setLoadingGeral(true);

    Promise.all([
      getKpis({ ano, crede_codigo: credeCodigo, id_municipio: idMunicipio }),
      getEvolucao({ crede_codigo: credeCodigo, id_municipio: idMunicipio }),
    ])
      .then(([kpiRes, evoRes]) => {
        if (!ativo) return;
        setKpis(kpiRes);
        setSerie(evoRes.serie);
        setErroApi(null);
      })
      .catch((err: Error) => {
        if (!ativo) return;
        setErroApi(err.message);
      })
      .finally(() => {
        if (ativo) setLoadingGeral(false);
      });

    return () => {
      ativo = false;
    };
  }, [ano, credeCodigo, idMunicipio, reloadToken]);

  // 3. Carrega comparador e ranking estadual
  useEffect(() => {
    if (ano === undefined) return;
    let ativo = true;
    setLoadingComp(true);

    getComparar({ modo: modoComp, ids: idsComp, ano })
      .then((res) => {
        if (!ativo) return;
        setComparacao(res);
      })
      .catch(() => {
        // erro tratado globalmente se necessário
      })
      .finally(() => {
        if (ativo) setLoadingComp(false);
      });

    return () => {
      ativo = false;
    };
  }, [ano, modoComp, idsComp, reloadToken]);

  // 4. Carrega escolas do município selecionado
  useEffect(() => {
    if (!idMunicipio || ano === undefined) {
      setEscolasData(null);
      return;
    }
    let ativo = true;
    setLoadingEscolas(true);

    getEscolas({
      id_municipio: idMunicipio,
      ano,
      rede: redeEscola || undefined,
      localizacao: locEscola || undefined,
      busca: buscaEscola || undefined,
    })
      .then((res) => {
        if (!ativo) return;
        setEscolasData(res);
      })
      .finally(() => {
        if (ativo) setLoadingEscolas(false);
      });

    return () => {
      ativo = false;
    };
  }, [idMunicipio, ano, redeEscola, locEscola, buscaEscola, reloadToken]);

  const handleTrocarModoComp = useCallback((novoModo: "municipio" | "crede") => {
    setModoComp(novoModo);
    if (novoModo === "municipio") {
      setIdsComp(["2304400", "2312908", "2307304", "2310506"]);
    } else {
      setIdsComp(["0", "6", "14", "19"]);
    }
  }, []);

  async function handleVerificarNovosDados() {
    setModalVerifAberto(true);
    setVerificando(true);
    setResVerif(null);
    setErroVerif(null);
    try {
      const res = await verificarNovosDados();
      setResVerif(res);
    } catch (err) {
      setErroVerif(err instanceof Error ? err.message : "Erro inesperado na verificação.");
    } finally {
      setVerificando(false);
    }
  }

  function handleAbrirAtualizar() {
    setModalVerifAberto(false);
    setResAtual(null);
    setErroAtual(null);
    setModalAtualAberto(true);
  }

  async function handleConfirmarAtualizacao() {
    setAtualizando(true);
    setResAtual(null);
    setErroAtual(null);
    try {
      const res = await atualizarDados();
      setResAtual(res);
      if (res.sucesso) {
        setReloadToken((t) => t + 1);
      }
    } catch (err) {
      setErroAtual(err instanceof Error ? err.message : "Erro inesperado ao atualizar os dados.");
    } finally {
      setAtualizando(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">
      <Header
        anos={filtros?.anos ?? []}
        verificando={verificando}
        atualizando={atualizando}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((d) => !d)}
        onVerificar={handleVerificarNovosDados}
        onAbrirAtualizar={handleAbrirAtualizar}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-5">
        {erroApi && (
          <div className="rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 px-4 py-3 text-sm text-rose-800 dark:text-rose-200">
            {erroApi}
          </div>
        )}

        <GlobalFilters
          anos={filtros?.anos ?? []}
          credes={filtros?.credes ?? []}
          municipios={filtros?.municipios ?? []}
          ano={ano}
          credeCodigo={credeCodigo}
          idMunicipio={idMunicipio}
          onChangeAno={setAno}
          onChangeCrede={setCredeCodigo}
          onChangeMunicipio={(cod) => {
            setIdMunicipio(cod);
            setRedeEscola("");
            setLocEscola("");
            setBuscaEscola("");
          }}
          onLimparFiltros={() => {
            setCredeCodigo(null);
            setIdMunicipio(null);
            setRedeEscola("");
            setLocEscola("");
            setBuscaEscola("");
          }}
        />

        {/* Abas de navegação */}
        <nav className="flex items-center gap-1.5 border-b border-slate-200 dark:border-slate-800 overflow-x-auto">
          {(
            [
              ["visao_geral", "Visão Geral & Evolução", BarChart3],
              ["comparador", "Comparador & Ranking Estadual", Scale],
              ["escolas", "Escolas do Município", Building2],
            ] as const
          ).map(([id, label, Icon]) => (
            <button
              key={id}
              type="button"
              onClick={() => setAba(id)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition whitespace-nowrap cursor-pointer ${
                aba === id
                  ? "border-teal-700 dark:border-teal-400 text-teal-800 dark:text-teal-400"
                  : "border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200"
              }`}
            >
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </nav>

        {/* Conteúdo das abas */}
        {aba === "visao_geral" && (
          <div className="space-y-5">
            <KpiCards kpis={kpis} loading={loadingGeral} />
            <EvolutionCharts serie={serie} kpis={kpis} loading={loadingGeral} darkMode={darkMode} />
          </div>
        )}

        {aba === "comparador" && (
          <ComparatorSection
            modo={modoComp}
            idsSelecionados={idsComp}
            comparacao={comparacao}
            municipios={filtros?.municipios ?? []}
            credes={filtros?.credes ?? []}
            loading={loadingComp}
            darkMode={darkMode}
            onChangeModo={handleTrocarModoComp}
            onChangeIds={setIdsComp}
            onSelecionarMunicipioGlobal={(cod) => {
              setIdMunicipio(cod);
              setAba("visao_geral");
            }}
          />
        )}

        {aba === "escolas" && (
          <SchoolsSection
            idMunicipio={idMunicipio}
            municipios={filtros?.municipios ?? []}
            escolasData={escolasData}
            loading={loadingEscolas}
            rede={redeEscola}
            localizacao={locEscola}
            busca={buscaEscola}
            onChangeRede={setRedeEscola}
            onChangeLocalizacao={setLocEscola}
            onChangeBusca={setBuscaEscola}
            onEscolherMunicipio={(cod) => setIdMunicipio(cod)}
          />
        )}
      </main>

      <footer className="border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 py-4 mt-8 transition-colors">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span>Observatório do Ceará - Módulo Educação (INEP, Censo Escolar, IDEB e IBGE)</span>
          <span>Chave territorial: id_municipio (IBGE 7 dígitos)</span>
        </div>
      </footer>

      <ModalVerificacao
        aberto={modalVerifAberto}
        carregando={verificando}
        resultado={resVerif}
        erro={erroVerif}
        onFechar={() => setModalVerifAberto(false)}
        onAtualizarAgora={handleAbrirAtualizar}
      />

      <ModalAtualizacao
        aberto={modalAtualAberto}
        executando={atualizando}
        resultado={resAtual}
        erro={erroAtual}
        onFechar={() => setModalAtualAberto(false)}
        onConfirmarExecucao={handleConfirmarAtualizacao}
      />
    </div>
  );
}
