import type {
  AtualizarDadosResponse,
  CompararResponse,
  EscolasResponse,
  EvolucaoResponse,
  FiltrosResponse,
  KpisResponse,
  VerificarNovosDadosResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let msg = `Erro HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) msg = body.detail;
    } catch {
      // ignora erro de parse
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export function getFiltros(): Promise<FiltrosResponse> {
  return fetchJson<FiltrosResponse>("/api/filtros");
}

export function getKpis(params: {
  ano?: number;
  crede_codigo?: number | null;
  id_municipio?: string | null;
}): Promise<KpisResponse> {
  const q = new URLSearchParams();
  if (params.ano !== undefined) q.set("ano", String(params.ano));
  if (params.id_municipio) q.set("id_municipio", params.id_municipio);
  else if (params.crede_codigo !== null && params.crede_codigo !== undefined) {
    q.set("crede_codigo", String(params.crede_codigo));
  }
  return fetchJson<KpisResponse>(`/api/kpis?${q.toString()}`);
}

export function getEvolucao(params: {
  crede_codigo?: number | null;
  id_municipio?: string | null;
}): Promise<EvolucaoResponse> {
  const q = new URLSearchParams();
  if (params.id_municipio) q.set("id_municipio", params.id_municipio);
  else if (params.crede_codigo !== null && params.crede_codigo !== undefined) {
    q.set("crede_codigo", String(params.crede_codigo));
  }
  return fetchJson<EvolucaoResponse>(`/api/evolucao?${q.toString()}`);
}

export function getComparar(params: {
  modo: "municipio" | "crede";
  ids: string[];
  ano?: number;
}): Promise<CompararResponse> {
  const q = new URLSearchParams();
  q.set("modo", params.modo);
  if (params.ids.length > 0) q.set("ids", params.ids.join(","));
  if (params.ano !== undefined) q.set("ano", String(params.ano));
  return fetchJson<CompararResponse>(`/api/comparar?${q.toString()}`);
}

export function getEscolas(params: {
  id_municipio: string;
  ano?: number;
  rede?: string;
  localizacao?: string;
  busca?: string;
}): Promise<EscolasResponse> {
  const q = new URLSearchParams();
  q.set("id_municipio", params.id_municipio);
  if (params.ano !== undefined) q.set("ano", String(params.ano));
  if (params.rede) q.set("rede", params.rede);
  if (params.localizacao) q.set("localizacao", params.localizacao);
  if (params.busca) q.set("busca", params.busca);
  return fetchJson<EscolasResponse>(`/api/escolas?${q.toString()}`);
}

export function verificarNovosDados(): Promise<VerificarNovosDadosResponse> {
  return fetchJson<VerificarNovosDadosResponse>("/api/verificar-novos-dados");
}

export function atualizarDados(): Promise<AtualizarDadosResponse> {
  return fetchJson<AtualizarDadosResponse>("/api/atualizar-dados", {
    method: "POST",
  });
}
