export const API = import.meta.env.VITE_API_BASE_URL || ''
export type Result = {sql?:string; raw_generation?:string; model_type?:string; latency_ms?:number; is_valid_sql?:boolean; is_safe?:boolean; truncated?:boolean; error?:string|null; validation_error?:string|null; schema_valid?:boolean|null; schema_error?:string|null; normalized_sql?:string}
export type Example = {question:string; schema:string; reference_sql:string; before_sql:string; after_sql:string; before_ms:string; after_ms:string; before_exact_match:boolean; after_exact_match:boolean; before_valid:boolean; after_valid:boolean}
export async function request<T>(path:string, init?:RequestInit):Promise<T> {
  const response = await fetch(`${API}${path}`, { ...init, headers:{'Content-Type':'application/json', ...init?.headers} })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || data.error || `Request failed (${response.status})`)
  return data as T
}
export const post = <T>(path:string, body:unknown) => request<T>(path,{method:'POST',body:JSON.stringify(body)})
