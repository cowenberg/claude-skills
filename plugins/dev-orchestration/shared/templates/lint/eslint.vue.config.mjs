// ESLint flat config for Vue 3 + TypeScript with the Clean Code limits (references/clean-code.md).
// Dev dependencies: eslint, @eslint/js, typescript-eslint, eslint-plugin-vue (verify current versions).
import js from "@eslint/js";
import pluginVue from "eslint-plugin-vue";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

const cleanCode = {
  // Rule 1: at most three parameters (`this` does not count).
  "max-params": "off",
  "@typescript-eslint/max-params": ["error", { max: 3, countVoidThis: false }],
  // Rule 2: at most three nesting levels in the logic. Template depth is kept low by small components.
  "max-depth": ["error", 3],
  "max-nested-callbacks": ["error", 3],
  complexity: ["error", 8],
  "max-lines-per-function": ["warn", { max: 40, skipBlankLines: true, skipComments: true }],
};

export default defineConfig([
  { ignores: ["dist/**", "coverage/**", "node_modules/**"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...pluginVue.configs["flat/recommended"],
  {
    files: ["**/*.vue"],
    languageOptions: { parserOptions: { parser: tseslint.parser } },
  },
  {
    files: ["**/*.{ts,vue}"],
    rules: { ...cleanCode, "vue/max-props": ["warn", { maxProps: 6 }] },
  },
  {
    files: ["**/*.{test,spec}.ts", "tests/**"],
    rules: { "max-nested-callbacks": ["error", 5], "max-lines-per-function": "off" },
  },
]);
