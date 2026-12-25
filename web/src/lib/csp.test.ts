import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { CSP, CSP_HEADER } from "./csp";

// The server's configuration is a file outside web/, written by hand. These checks keep it in step
// with what the build puts in the page.
const SERVER = readFileSync(new URL("../../../deploy/app.caddy", import.meta.url), "utf-8");

describe("content security policy", () => {
  it("allows the app's own origin and nothing else", () => {
    expect(CSP).toContain("default-src 'self'");
    expect(CSP).not.toMatch(/https?:|\*|unsafe|data:/);
  });

  it("is sent by the server as the page declares it, plus the ban on framing", () => {
    expect(CSP_HEADER).toBe(`${CSP}; frame-ancestors 'none'`);
    const sent = /^\s*Content-Security-Policy "([^"]+)"$/m.exec(SERVER)?.[1];
    expect(sent).toBe(CSP_HEADER);
  });
});

describe("serving the encrypted file", () => {
  it("is never cached", () => {
    // From the opening of the block to its closing brace, which stands alone on a line.
    const dataBlock = /^\thandle \/data\.bin \{\n([\s\S]*?)^\t\}$/m.exec(SERVER)?.[1];
    expect(dataBlock).toMatch(/^\s*header Cache-Control no-store$/m);
    expect(dataBlock).toMatch(/^\s*file_server$/m);
  });

  it("keeps no access log", () => {
    const directives = SERVER.split("\n").filter((line) => !line.trim().startsWith("#"));
    expect(directives.join("\n")).not.toMatch(/^\s*log\b/m);
  });
});
