import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  RefreshCw,
  WifiOff,
  X,
  XCircle,
} from "lucide-react";
import type { AtualizarDadosResponse, VerificarNovosDadosResponse } from "../types";

interface ModalVerificacaoProps {
  aberto: boolean;
  carregando: boolean;
  resultado: VerificarNovosDadosResponse | null;
  erro: string | null;
  onFechar: () => void;
  onAtualizarAgora: () => void;
}

export function ModalVerificacao({
  aberto,
  carregando,
  resultado,
  erro,
  onFechar,
  onAtualizarAgora,
}: ModalVerificacaoProps) {
  if (!aberto) return null;

  const fontes = resultado?.fontes ? Object.values(resultado.fontes) : [];

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-[2px] flex items-center justify-center p-4">
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xl w-full max-w-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
            Verificação de Dados Oficiais (INEP & IBGE)
          </h3>
          <button
            type="button"
            onClick={onFechar}
            className="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          {carregando ? (
            <div className="py-8 flex flex-col items-center gap-3 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-teal-600 dark:text-teal-400" />
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                Consultando últimos anos disponíveis no BigQuery (Base dos Dados)...
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Comparando Censo Escolar, IDEB e PNAD Contínua com a base local.
              </p>
            </div>
          ) : erro ? (
            <div className="rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 p-4 flex items-start gap-3">
              <XCircle className="h-5 w-5 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
              <div className="text-sm text-rose-800 dark:text-rose-200">{erro}</div>
            </div>
          ) : resultado ? (
            <>
              <div
                className={`rounded-xl p-4 border flex items-start gap-3 ${
                  resultado.status === "offline" || resultado.status === "sem_autenticacao"
                    ? "bg-amber-50 dark:bg-amber-950/50 border-amber-200 dark:border-amber-800 text-amber-900 dark:text-amber-200"
                    : resultado.tem_novidades
                    ? "bg-teal-50 dark:bg-teal-950/60 border-teal-200 dark:border-teal-800 text-teal-900 dark:text-teal-200"
                    : resultado.status === "ok"
                    ? "bg-emerald-50 dark:bg-emerald-950/50 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200"
                    : "bg-rose-50 dark:bg-rose-950/50 border-rose-200 dark:border-rose-800 text-rose-900 dark:text-rose-200"
                }`}
              >
                {resultado.status === "offline" || resultado.status === "sem_autenticacao" ? (
                  <WifiOff className="h-5 w-5 shrink-0 mt-0.5" />
                ) : resultado.tem_novidades ? (
                  <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
                ) : resultado.status === "ok" ? (
                  <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5" />
                ) : (
                  <XCircle className="h-5 w-5 shrink-0 mt-0.5" />
                )}
                <div className="text-sm">{resultado.mensagem}</div>
              </div>

              {fontes.length > 0 && (
                <div className="border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">
                  <table className="w-full text-xs">
                    <thead className="bg-slate-50 dark:bg-slate-800/80 border-b border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">
                      <tr>
                        <th className="py-2 px-3 text-left font-semibold">Fonte Oficial</th>
                        <th className="py-2 px-3 text-center font-semibold">Local</th>
                        <th className="py-2 px-3 text-center font-semibold">BigQuery</th>
                        <th className="py-2 px-3 text-right font-semibold">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 tabular-nums">
                      {fontes.map((f) => (
                        <tr key={f.nome}>
                          <td className="py-2.5 px-3 font-medium text-slate-800 dark:text-slate-200">
                            {f.nome}
                          </td>
                          <td className="py-2.5 px-3 text-center text-slate-700 dark:text-slate-300">
                            {f.ultimo_ano_local ?? "—"}
                          </td>
                          <td className="py-2.5 px-3 text-center text-slate-700 dark:text-slate-300">
                            {f.ultimo_ano_remoto ?? "—"}
                          </td>
                          <td className="py-2.5 px-3 text-right">
                            {f.tem_novidades ? (
                              <span className="px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950/80 text-amber-800 dark:text-amber-300 font-semibold">
                                Novo ano
                              </span>
                            ) : f.ultimo_ano_remoto !== null ? (
                              <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-800 dark:text-emerald-300 font-semibold">
                                Atualizado
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400">
                                Não verificado
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : null}
        </div>

        <div className="px-5 py-3.5 bg-slate-50 dark:bg-slate-800/60 border-t border-slate-100 dark:border-slate-800 flex items-center justify-end gap-2">
          {resultado?.tem_novidades && (
            <button
              type="button"
              onClick={onAtualizarAgora}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium bg-teal-700 dark:bg-teal-600 text-white hover:bg-teal-800 dark:hover:bg-teal-500 cursor-pointer"
            >
              <RefreshCw className="h-4 w-4" />
              Atualizar Dados Agora
            </button>
          )}
          <button
            type="button"
            onClick={onFechar}
            className="px-3.5 py-2 rounded-lg text-sm font-medium border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 cursor-pointer"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>
  );
}

interface ModalAtualizacaoProps {
  aberto: boolean;
  executando: boolean;
  resultado: AtualizarDadosResponse | null;
  erro: string | null;
  onFechar: () => void;
  onConfirmarExecucao: () => void;
}

export function ModalAtualizacao({
  aberto,
  executando,
  resultado,
  erro,
  onFechar,
  onConfirmarExecucao,
}: ModalAtualizacaoProps) {
  if (!aberto) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-[2px] flex items-center justify-center p-4">
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xl w-full max-w-3xl max-h-[88vh] flex flex-col overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between shrink-0">
          <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
            Atualização Completa do Pipeline ETL
          </h3>
          <button
            type="button"
            onClick={onFechar}
            disabled={executando}
            className="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 disabled:opacity-40 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-4">
          {!executando && !resultado && !erro && (
            <div className="space-y-3">
              <p className="text-sm text-slate-700 dark:text-slate-300">
                Esta ação vai executar o pipeline oficial em sequência usando os scripts já validados do projeto:
              </p>
              <ol className="list-decimal list-inside text-xs text-slate-600 dark:text-slate-300 space-y-1 bg-slate-50 dark:bg-slate-800/80 rounded-xl p-3.5 border border-slate-200 dark:border-slate-700 font-mono">
                <li>scripts/etl_educacao.py</li>
                <li>scripts/etl_complementar.py</li>
                <li>scripts/auditoria_qualidade.py</li>
                <li>scripts/migrar_para_postgres.py</li>
              </ol>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                O processo consulta o BigQuery (Base dos Dados), atualiza o PostgreSQL e os CSVs locais, e costuma levar cerca de 1 a 2 minutos. Ao finalizar, todos os gráficos e tabelas são recarregados automaticamente.
              </p>
            </div>
          )}

          {executando && (
            <div className="py-10 flex flex-col items-center gap-3 text-center">
              <Loader2 className="h-9 w-9 animate-spin text-teal-600 dark:text-teal-400" />
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                Executando pipeline ETL + Auditoria + Carga PostgreSQL...
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md">
                Aguarde enquanto os 4 scripts finalizam. Não feche esta janela; o relatório de qualidade aparecerá aqui assim que terminar.
              </p>
            </div>
          )}

          {erro && (
            <div className="rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 p-4 flex items-start gap-3">
              <XCircle className="h-5 w-5 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
              <div className="text-sm text-rose-800 dark:text-rose-200">{erro}</div>
            </div>
          )}

          {resultado && (
            <div className="space-y-4">
              <div
                className={`rounded-xl p-4 border flex items-center justify-between gap-3 ${
                  resultado.sucesso
                    ? "bg-emerald-50 dark:bg-emerald-950/50 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200"
                    : "bg-rose-50 dark:bg-rose-950/50 border-rose-200 dark:border-rose-800 text-rose-900 dark:text-rose-200"
                }`}
              >
                <div className="flex items-center gap-2.5 text-sm font-medium">
                  {resultado.sucesso ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  ) : (
                    <XCircle className="h-5 w-5 text-rose-600 dark:text-rose-400 shrink-0" />
                  )}
                  <span>{resultado.mensagem}</span>
                </div>
                <span className="text-xs font-mono shrink-0">{resultado.duracao_total_s}s</span>
              </div>

              <div className="space-y-1.5">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Etapas executadas
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {resultado.etapas.map((et) => (
                    <div
                      key={et.script}
                      className={`rounded-lg border p-2.5 text-xs flex items-center justify-between ${
                        et.ok
                          ? "border-emerald-200 dark:border-emerald-800 bg-emerald-50/50 dark:bg-emerald-950/30"
                          : "border-rose-200 dark:border-rose-800 bg-rose-50/60 dark:bg-rose-950/40"
                      }`}
                    >
                      <div>
                        <div className="font-semibold text-slate-800 dark:text-slate-100">
                          {et.etapa}
                        </div>
                        <div className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                          {et.script}
                        </div>
                      </div>
                      <span
                        className={`font-mono font-semibold ${
                          et.ok
                            ? "text-emerald-700 dark:text-emerald-400"
                            : "text-rose-700 dark:text-rose-400"
                        }`}
                      >
                        {et.ok ? `OK (${et.duracao_s}s)` : `Erro (${et.returncode})`}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {resultado.relatorio_qualidade && (
                <div className="space-y-1.5">
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                    Relatório de Qualidade (data/processed/relatorio_qualidade_dados.txt)
                  </h4>
                  <pre className="bg-slate-950 text-slate-100 border border-slate-800 rounded-xl p-4 text-[11px] leading-relaxed overflow-x-auto max-h-72">
                    {resultado.relatorio_qualidade}
                  </pre>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="px-5 py-3.5 bg-slate-50 dark:bg-slate-800/60 border-t border-slate-100 dark:border-slate-800 flex items-center justify-end gap-2 shrink-0">
          {!executando && !resultado && (
            <button
              type="button"
              onClick={onConfirmarExecucao}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-teal-700 dark:bg-teal-600 text-white hover:bg-teal-800 dark:hover:bg-teal-500 cursor-pointer"
            >
              <RefreshCw className="h-4 w-4" />
              Executar Atualização
            </button>
          )}
          <button
            type="button"
            onClick={onFechar}
            disabled={executando}
            className="px-4 py-2 rounded-lg text-sm font-medium border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-40 cursor-pointer"
          >
            {resultado ? "Concluir" : "Cancelar"}
          </button>
        </div>
      </div>
    </div>
  );
}
