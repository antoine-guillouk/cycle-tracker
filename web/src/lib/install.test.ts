import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// What makes the app installable on the Home Screen (ADR 0012): the manifest, the icons and the
// links to them. They are static files, so they are checked as files.
const file = (path: string): Buffer => readFileSync(new URL(`../../${path}`, import.meta.url));

const MANIFEST = JSON.parse(file("public/manifest.webmanifest").toString("utf-8")) as {
  name: string;
  short_name: string;
  display: string;
  start_url: string;
  scope: string;
  icons: { src: string; sizes: string; type: string }[];
  [other: string]: unknown;
};
const PAGE = file("index.html").toString("utf-8");

/** Width, height and colour type, read from the header of a PNG file. */
function pngHeader(bytes: Buffer): { width: number; height: number; colourType: number } {
  expect(bytes.subarray(1, 4).toString("ascii")).toBe("PNG");
  expect(bytes.subarray(12, 16).toString("ascii")).toBe("IHDR");
  return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20), colourType: bytes[25]! };
}

const RGB_WITHOUT_ALPHA = 2;

describe("installing on the Home Screen", () => {
  it("opens as an app of its own, from the root of the site", () => {
    expect(MANIFEST.display).toBe("standalone");
    expect(MANIFEST.start_url).toBe("/");
    expect(MANIFEST.scope).toBe("/");
  });

  it("shows a neutral name, on the Home Screen and in the page title", () => {
    expect(MANIFEST.name).toBe("Orbite");
    expect(MANIFEST.short_name).toBe("Orbite");
    expect(PAGE).toContain("<title>Orbite</title>");
  });

  it("describes itself nowhere: the name is all the phone shows", () => {
    expect(MANIFEST).not.toHaveProperty("description");
    expect(MANIFEST).not.toHaveProperty("categories");
    expect(MANIFEST).not.toHaveProperty("screenshots");
  });

  it("has every icon the manifest names, at the size it gives", () => {
    expect(MANIFEST.icons.map((icon) => icon.sizes)).toEqual(["192x192", "512x512"]);
    for (const icon of MANIFEST.icons) {
      const { width, height } = pngHeader(file(`public${icon.src}`));
      expect(`${width}x${height}`).toBe(icon.sizes);
      expect(icon.type).toBe("image/png");
    }
  });

  it("has a 180 pixel icon for iOS, which ignores the manifest's icons", () => {
    expect(pngHeader(file("public/apple-touch-icon.png"))).toMatchObject({ width: 180, height: 180 });
    expect(PAGE).toContain('<link rel="apple-touch-icon" href="/apple-touch-icon.png" />');
  });

  it("keeps the icons opaque, because iOS paints transparency black", () => {
    for (const name of ["apple-touch-icon.png", "icon-192.png", "icon-512.png"]) {
      expect(pngHeader(file(`public/${name}`)).colourType).toBe(RGB_WITHOUT_ALPHA);
    }
  });

  it("links the manifest from the page", () => {
    expect(PAGE).toContain('<link rel="manifest" href="/manifest.webmanifest" />');
  });

  it("loads the manifest and the icons from its own origin only, as the CSP requires", () => {
    const linked = [...PAGE.matchAll(/<link[^>]*href="([^"]+)"/g)].map((match) => match[1]);
    const named = [MANIFEST.start_url, MANIFEST.scope, ...MANIFEST.icons.map((icon) => icon.src)];
    for (const address of [...linked, ...named]) expect(address).toMatch(/^\/(?!\/)/);
  });
});
