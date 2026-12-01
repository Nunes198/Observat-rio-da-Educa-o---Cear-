export interface CredeOption {
  crede_codigo: number;
  crede_nome: string;
  macrorregiao: string | null;
  qtd_municipios: number;
}

export interface MunicipioOption {
  id_municipio: string;
  nome_municipio: string;
  crede_codigo: number | null;
  crede_nome: string | null;
  macrorregiao: string | null;
  populacao_censo2022: number | null;
  populacao_0_a_17: number | null;
}

export interface FiltrosResponse {
  banco_ativo: "postgresql" | "sqlite";
  anos: number[];
  ultimo_ano: number | null;
  credes: CredeOption[];
  municipios: MunicipioOption[];
}

export interface KpisResponse {
  banco_ativo: string;
  ano: number;
  ano_ideb_referencia: number;
  ano_inep_referencia: number;
  escopo: string;
  total_municipios: number;
  escolas_ativas: number;
  escolas_municipais: number;
  escolas_estaduais: number;
  escolas_privadas: number;
  mat_total: number;
  mat_rede_municipal: number;
  mat_infantil: number;
  mat_fundamental: number;
  mat_medio: number;
  mat_profissional: number;
  mat_eja: number;
  variacao_mat_pct: number | null;
  pct_tempo_integral: number | null;
  pct_internet_banda_larga: number | null;
  pct_agua_potavel: number | null;
  pct_laboratorio_info: number | null;
  ideb_anos_iniciais: number | null;
  ideb_anos_finais: number | null;
  ideb_ensino_medio: number | null;
  taxa_abandono_ef: number | null;
  taxa_abandono_medio: number | null;
  taxa_distorcao_ef: number | null;
  taxa_distorcao_idade_serie: number | null;
  taxa_cobertura_0_a_17: number | null;
  populacao_censo2022: number;
  populacao_0_a_17: number;
  pnad_analfabetismo_15_mais: number | null;
}

export interface EvolucaoPonto {
  ano: number;
  escolas_ativas: number;
  mat_total: number;
  mat_rede_municipal: number;
  mat_infantil: number;
  mat_fundamental: number;
  mat_medio: number;
  mat_profissional: number;
  mat_eja: number;
  pct_tempo_integral: number | null;
  pct_internet_banda_larga: number | null;
  pct_agua_potavel: number | null;
  pct_laboratorio_info: number | null;
  ideb_anos_iniciais: number | null;
  ideb_anos_finais: number | null;
  ideb_ensino_medio: number | null;
  taxa_abandono_ef: number | null;
  taxa_abandono_medio: number | null;
  taxa_distorcao_ef: number | null;
  taxa_distorcao_idade_serie: number | null;
  taxa_cobertura_0_a_17: number | null;
  pnad_analfabetismo_15_mais: number | null;
}

export interface EvolucaoResponse {
  banco_ativo: string;
  serie: EvolucaoPonto[];
}

export interface ItemComparacao {
  id: string;
  nome: string;
  crede_codigo: number | null;
  crede_nome: string | null;
  macrorregiao: string | null;
  qtd_municipios?: number;
  populacao_censo2022: number | null;
  populacao_0_a_17: number | null;
  escolas_ativas: number;
  escolas_municipais: number;
  escolas_estaduais: number;
  escolas_privadas: number;
  mat_total: number;
  mat_rede_municipal: number;
  mat_infantil: number;
  mat_fundamental: number;
  mat_medio: number;
  mat_profissional: number;
  mat_eja: number;
  pct_tempo_integral: number | null;
  pct_internet_banda_larga: number | null;
  pct_agua_potavel: number | null;
  pct_laboratorio_info: number | null;
  taxa_cobertura_0_a_17: number | null;
  ideb_anos_iniciais: number | null;
  ideb_anos_finais: number | null;
  ideb_ensino_medio: number | null;
  ideb_publica_iniciais: number | null;
  ideb_privada_iniciais: number | null;
  taxa_abandono_ef: number | null;
  taxa_abandono_medio: number | null;
  taxa_distorcao_ef: number | null;
  taxa_distorcao_idade_serie: number | null;
}

export interface CompararResponse {
  banco_ativo: string;
  ano: number;
  modo: "municipio" | "crede";
  ano_ideb_referencia: number;
  ano_inep_referencia: number;
  itens: ItemComparacao[];
  ranking: ItemComparacao[];
}

export interface EscolaRegistro {
  id_escola: string;
  nome_escola: string;
  dependencia_adm: string;
  localizacao: string;
  ano: number;
  mat_total: number;
  mat_infantil: number;
  mat_fundamental: number;
  mat_medio: number;
  mat_profissional: number;
  mat_eja: number;
  mat_tempo_integral: number;
  qtd_docentes: number;
  in_internet_banda_larga: number | null;
  in_agua_potavel: number | null;
  in_esgoto_rede_publica: number | null;
  in_laboratorio_info: number | null;
  in_biblioteca: number | null;
}

export interface EscolasResponse {
  banco_ativo: string;
  ano: number;
  id_municipio: string;
  nome_municipio: string;
  crede_nome: string | null;
  redes_disponiveis: string[];
  localizacoes_disponiveis: string[];
  resumo: {
    total_escolas: number;
    total_matriculas: number;
    total_docentes: number;
    pct_internet: number | null;
    pct_lab_info: number | null;
    pct_biblioteca: number | null;
  };
  escolas: EscolaRegistro[];
}

export interface FonteVerificacao {
  nome: string;
  ultimo_ano_local: number | null;
  ultimo_ano_remoto: number | null;
  tem_novidades: boolean;
}

export interface VerificarNovosDadosResponse {
  status: string;
  banco_local?: string;
  tem_novidades: boolean;
  ultimo_ano_local?: number | null;
  ultimo_ano_remoto?: number | null;
  fontes?: Record<string, FonteVerificacao>;
  verificado_em?: string;
  mensagem: string;
  detalhe_erro?: string;
}

export interface EtapaAtualizacao {
  etapa: string;
  script: string;
  ok: boolean;
  returncode: number;
  duracao_s: number;
  stdout: string;
  stderr: string;
}

export interface AtualizarDadosResponse {
  status: string;
  sucesso: boolean;
  duracao_total_s: number;
  finalizado_em: string;
  etapas: EtapaAtualizacao[];
  relatorio_qualidade: string;
  mensagem: string;
}
