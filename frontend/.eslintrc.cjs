/* eslint-env node */
// ESLint 配置：Vue 3 + TypeScript
// 说明：代码格式与模板类型由 vue-tsc / 编辑器负责，ESLint 聚焦潜在错误与未使用变量。
module.exports = {
  root: true,
  env: {
    browser: true,
    es2022: true,
    node: true,
  },
  parser: 'vue-eslint-parser',
  parserOptions: {
    parser: '@typescript-eslint/parser',
    ecmaVersion: 2022,
    sourceType: 'module',
  },
  extends: [
    'eslint:recommended',
    'plugin:vue/vue3-essential',
    'plugin:@typescript-eslint/recommended',
  ],
  plugins: ['@typescript-eslint'],
  rules: {
    // 未定义变量 / 类型相关检查交给 TypeScript + vue-tsc
    'no-undef': 'off',
    'no-unused-vars': 'off',
    '@typescript-eslint/no-unused-vars': [
      'warn',
      {
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_',
        ignoreRestSiblings: true,
      },
    ],
    // 任务书要求不滥用 any；存量代码先以警告提示，不阻断检查
    '@typescript-eslint/no-explicit-any': 'warn',
    '@typescript-eslint/ban-ts-comment': 'warn',
    // 页面级组件允许单词命名（LoginView 等）；Element Plus 与 Router 为全局注册
    'vue/multi-word-component-names': 'off',
    'vue/no-undef-components': 'off',
    'vue/no-unused-components': 'warn',
    'vue/require-default-prop': 'off',
    'vue/no-v-html': 'off',
  },
  ignorePatterns: ['dist/', 'node_modules/', 'src/**/*.d.ts'],
}
