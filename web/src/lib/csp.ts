// The Content-Security-Policy of the app. The build writes it into the page as a <meta>, and the
// server sends it again as a header (deploy/app.caddy). It lives here so that a test can hold the
// two together.

export const CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self'",
  "connect-src 'self'",
  "img-src 'self'",
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
].join("; ");

/** What the server sends: browsers ignore `frame-ancestors` in a <meta>, so only a header can set it. */
export const CSP_HEADER = `${CSP}; frame-ancestors 'none'`;
