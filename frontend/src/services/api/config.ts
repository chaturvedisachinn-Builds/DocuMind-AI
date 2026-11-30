
export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8001'

export const USE_MOCK: boolean =
  (import.meta.env.VITE_USE_MOCK ?? 'false') === 'true'
