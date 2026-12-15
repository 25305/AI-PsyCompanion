/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** 后端接口基址，如 /api/v1 */
  readonly VITE_API_BASE_URL: string
  /** 应用标题 */
  readonly VITE_APP_TITLE: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
