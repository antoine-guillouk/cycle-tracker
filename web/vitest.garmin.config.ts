import { defineConfig } from "vitest/config";

// Only for `npm run check:garmin`: the real-data check, kept apart from the unit tests.
export default defineConfig({
  test: { include: ["garmin-check/*.check.ts"], reporters: ["verbose"] },
});
