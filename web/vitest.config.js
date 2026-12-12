import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    globals: true,
    restoreMocks: true,
    coverage: {
      provider: "v8",
      all: true,
      include: ["app/static/**/*.js"],
      reporter: ["text", "html"]
    }
  }
});