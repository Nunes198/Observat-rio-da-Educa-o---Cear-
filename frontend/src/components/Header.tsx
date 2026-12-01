import { GraduationCap, Loader2, Moon, RefreshCw, SearchCheck, Sun } from "lucide-react";

interface HeaderProps {
  anos: number[];
  verificando: boolean;
  atualizando: boolean;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  onVerificar: () => void;
  onAbrirAtualizar: () => void;
}

export function Header({
  anos,
  verificando,
  atualizando,
  darkMode,
  onToggleDarkMode,
  onVerificar,
  onAbrirAtualizar,
}: HeaderProps) {
  const anoMin = anos.length > 0 ? Math.min(...anos) : null;
  const anoMax = anos.length > 0 ? Math.max(...anos) : null;

  return (
    <header className="bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 sticky top-0 z-30 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-teal-700 dark:bg-teal-600 text-white flex items-center justify-center shadow-sm shrink-0">
            <GraduationCap className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-lg sm:text-xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
                Observatório da Educação - Ceará
              </h1>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              184 municípios • 20 CREDEs + SEFOR
              {anoMin && anoMax ? ` • Série histórica ${anoMin} a ${anoMax}` : ""}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            type="button"
            onClick={onToggleDarkMode}
            title={darkMode ? "Mudar para modo claro" : "Mudar para modo escuro"}
            className="inline-flex items-center justify-center p-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-amber-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition cursor-pointer"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <button
            type="button"
            onClick={onVerificar}
            disabled={verificando || atualizando}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 hover:border-slate-400 dark:hover:border-slate-600 disabled:opacity-60 disabled:cursor-not-allowed transition cursor-pointer"
          >
            {verificando ? (
              <Loader2 className="h-4 w-4 animate-spin text-teal-600 dark:text-teal-400" />
            ) : (
              <SearchCheck className="h-4 w-4 text-teal-700 dark:text-teal-400" />
            )}
            {verificando ? "Verificando..." : "Procurar Dados Novos"}
          </button>

          <button
            type="button"
            onClick={onAbrirAtualizar}
            disabled={atualizando}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium bg-teal-700 dark:bg-teal-600 text-white hover:bg-teal-800 dark:hover:bg-teal-500 disabled:opacity-60 disabled:cursor-not-allowed shadow-sm transition cursor-pointer"
          >
            {atualizando ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            {atualizando ? "Atualizando Base..." : "Atualizar Dados"}
          </button>
        </div>
      </div>
    </header>
  );
}
