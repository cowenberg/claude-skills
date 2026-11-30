// ESLint flat config with the Clean Code limits (references/clean-code.md).
// Verify rule names against the installed ESLint / typescript-eslint versions.
// For a JavaScript-only project, drop the typescript-eslint parts and keep the core `max-params`.
import js from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist/**", "build/**", "coverage/**", "node_modules/**", "spikes/**"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ["**/*.{js,jsx,mjs,ts,tsx}"],
    rules: {
      // Rule 1: at most three parameters (`this` does not count).
      "max-params": "off",
      "@typescript-eslint/max-params": ["error", { max: 3, countVoidThis: false }],
      // Rule 2: at most three nesting levels.
      "max-depth": ["error", 3],
      "max-nested-callbacks": ["error", 3],
      // Supporting rules.
      complexity: ["error", 8],
      "max-lines-per-function": ["warn", { max: 40, skipBlankLines: true, skipComments: true }],
      "no-else-return": "error",
      "prefer-const": "error",
      eqeqeq: "error",
    },
  },
  {
    // Tests: nested describe/it callbacks are structural.
    files: ["**/*.{test,spec}.{js,jsx,ts,tsx}", "tests/**"],
    rules: { "max-nested-callbacks": ["error", 5], "max-lines-per-function": "off" },
  },
);
