// ESLint flat config for React + TypeScript with the Clean Code limits (references/clean-code.md).
// Dev dependencies: eslint, @eslint/js, typescript-eslint, eslint-plugin-react-hooks (verify current versions).
import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

export default defineConfig([
  { ignores: ["dist/**", "coverage/**", "node_modules/**"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  reactHooks.configs.flat.recommended,
  {
    files: ["**/*.{ts,tsx}"],
    rules: {
      // Rule 1: at most three parameters. React components take one props object, which is the intended shape.
      "max-params": "off",
      "@typescript-eslint/max-params": ["error", { max: 3, countVoidThis: false }],
      // Rule 2: at most three nesting levels in the logic. JSX depth is kept low by small components.
      "max-depth": ["error", 3],
      "max-nested-callbacks": ["error", 3],
      complexity: ["error", 8],
      "max-lines-per-function": ["warn", { max: 60, skipBlankLines: true, skipComments: true }],
    },
  },
  {
    files: ["**/*.{test,spec}.{ts,tsx}", "tests/**"],
    rules: { "max-nested-callbacks": ["error", 5], "max-lines-per-function": "off" },
  },
]);
