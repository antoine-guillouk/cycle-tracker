<script lang="ts">
  import { onMount } from "svelte";
  import CycleView from "./CycleView.svelte";
  import { buildDashboard, type Dashboard } from "./lib/dashboard";
  import { type IsoDate, localDate } from "./lib/dates";
  import { EnvelopeError, importKey, unseal } from "./lib/envelope";
  import { forgetKey, loadKey, saveKey } from "./lib/keystore";
  import { LOAD_FAILURE_TEXT, formatDate, staleText } from "./lib/labels";
  import { type LoadFailure, fetchEnvelope } from "./lib/load";
  import { shouldReload } from "./lib/refresh";
  import { RING } from "./lib/ring";
  import { parseSnapshot } from "./lib/snapshot";
  import { todayOverride } from "./lib/today";

  // Development only: `?today=YYYY-MM-DD` shows the dashboard as of another day. The condition is
  // a build-time constant, so none of this reaches the production bundle.
  const simulatedToday = import.meta.env.DEV ? todayOverride(location.search) : null;

  type State =
    | { step: "loading" }
    | { step: "needs-key"; error?: string }
    | { step: "load-failed"; failure: LoadFailure }
    | { step: "error"; message: string }
    | { step: "ready"; dashboard: Dashboard; shownOn: IsoDate };

  let view = $state<State>({ step: "loading" });
  let keyInput = $state("");
  // Kept for this visit, so that loading can be tried again without asking for the key.
  let currentKey: CryptoKey | null = null;

  function today(): IsoDate {
    return simulatedToday ?? localDate(new Date());
  }

  /** Loads and shows the data. `quietly` leaves the current screen up until the result is known. */
  async function show(key: CryptoKey, quietly = false): Promise<void> {
    currentKey = key;
    if (!quietly) view = { step: "loading" };
    const loaded = await fetchEnvelope(fetch, `${import.meta.env.BASE_URL}data.bin`);
    // The key was forgotten or replaced while this was loading: its result is no longer wanted.
    if (currentKey !== key) return;
    if (!loaded.ok) {
      view = { step: "load-failed", failure: loaded.failure };
      return;
    }
    try {
      const snapshot = parseSnapshot(await unseal(key, loaded.bytes));
      const shownOn = today();
      view = { step: "ready", dashboard: buildDashboard(snapshot, shownOn), shownOn };
    } catch (error) {
      view = {
        step: "error",
        message:
          error instanceof EnvelopeError ? "Impossible de déchiffrer les données" : "Données illisibles",
      };
    }
  }

  async function submitKey(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    let key: CryptoKey;
    try {
      key = await importKey(keyInput);
    } catch {
      view = { step: "needs-key", error: "Clé invalide" };
      return;
    }
    keyInput = "";
    try {
      await saveKey(key);
    } catch {
      // The key still works for this visit; it will just be asked for again next time.
    }
    await show(key);
  }

  async function retry(): Promise<void> {
    if (currentKey) await show(currentKey);
    else view = { step: "needs-key" };
  }

  // An installed app is not reloaded when it is opened again. Coming back to it, a failed load is
  // tried again and a dashboard from another day is rebuilt, without flashing the loading screen
  // over a dashboard.
  function onReturn(): void {
    if (document.visibilityState !== "visible" || !currentKey) return;
    if (shouldReload(view, today())) void show(currentKey, view.step === "ready");
  }

  async function forget(): Promise<void> {
    currentKey = null;
    try {
      await forgetKey();
    } catch {
      // Nothing stored, or storage unavailable: either way there is no key to forget.
    }
    view = { step: "needs-key" };
  }

  onMount(async () => {
    let key: CryptoKey | null = null;
    try {
      key = await loadKey();
    } catch {
      key = null;
    }
    if (key) await show(key);
    else view = { step: "needs-key" };
  });
</script>

<svelte:document onvisibilitychange={onReturn} />

{#snippet quietRing()}
  <svg class="quiet-ring" viewBox={`0 0 ${RING.size} ${RING.size}`} aria-hidden="true">
    <circle cx={RING.size / 2} cy={RING.size / 2} r={RING.radius} />
  </svg>
{/snippet}

<main>
  {#if view.step === "loading"}
    <div class="card narrow centred" role="status">
      {@render quietRing()}
      <p class="muted">Chargement…</p>
    </div>
  {:else if view.step === "needs-key"}
    <form class="card narrow" onsubmit={submitKey}>
      <h1>Clé de déchiffrement</h1>
      <p class="muted">Collez la clé affichée par la synchronisation. Elle reste sur cet appareil.</p>
      <label for="key">Clé</label>
      <input
        id="key"
        type="password"
        autocomplete="off"
        autocapitalize="off"
        spellcheck="false"
        bind:value={keyInput}
        required
      />
      {#if view.error}<p class="error" role="alert">{view.error}</p>{/if}
      <button type="submit">Enregistrer</button>
    </form>
  {:else if view.step === "load-failed"}
    <!-- The key is not the problem here, so there is nothing to change: only to try again. -->
    {@const text = LOAD_FAILURE_TEXT[view.failure]}
    <div class="card narrow" role="alert">
      <h1>{text.title}</h1>
      <p class="muted">{text.advice}</p>
      <button type="button" onclick={retry}>Réessayer</button>
    </div>
  {:else if view.step === "error"}
    <div class="card narrow">
      <h1>{view.message}</h1>
      <button type="button" onclick={forget}>Changer la clé</button>
    </div>
  {:else}
    {@const d = view.dashboard}
    <div class="page">
      {#if d.stale}
        <p class="banner" role="status">{staleText(d.syncedDaysAgo)}</p>
      {/if}
      <div class="card">
        {#if d.kind === "empty"}
          <div class="empty">
            {@render quietRing()}
            <h1>Aucun cycle connu pour aujourd'hui</h1>
          </div>
        {:else}
          <CycleView {d} />
        {/if}
      </div>
      <div class="foot">
        <button type="button" class="link" onclick={forget}>Oublier la clé</button>
        {#if simulatedToday}
          <p class="muted dev">Mode développement : date simulée au {formatDate(simulatedToday)}</p>
        {/if}
      </div>
    </div>
  {/if}
</main>

<style>
  main {
    min-height: 100dvh;
    display: grid;
    place-items: center;
    padding: 24px 16px;
  }
  .page {
    width: min(100%, 880px);
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .card {
    padding: clamp(20px, 5vw, 40px);
    border-radius: 28px;
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow);
  }
  .card.narrow {
    width: min(100%, 26rem);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .card.centred {
    align-items: center;
    text-align: center;
  }
  h1 {
    margin: 0;
    font-size: 1.375rem;
    font-weight: 600;
    line-height: 1.3;
  }
  p {
    margin: 0;
  }
  .muted {
    color: var(--muted);
  }
  .quiet-ring {
    width: min(100%, 160px);
    fill: none;
    stroke: var(--track);
    stroke-width: 16;
  }
  .empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 24px;
    padding: 16px 0;
    text-align: center;
  }
  .banner {
    padding: 10px 16px;
    border-radius: 14px;
    background: var(--warn-bg);
    color: var(--warn-text);
  }
  .error {
    color: var(--error);
  }
  label {
    font-weight: 600;
    margin-top: 8px;
  }
  input {
    font: inherit;
    padding: 10px 14px;
    border-radius: 12px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: inherit;
  }
  button {
    font: inherit;
    margin-top: 12px;
    padding: 10px 20px;
    border-radius: 999px;
    border: 0;
    background: var(--accent);
    color: var(--on-accent);
    cursor: pointer;
  }
  .foot {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 8px 16px;
    padding: 0 8px;
    font-size: 0.875rem;
  }
  button.link {
    margin: 0;
    padding: 4px 0;
    background: none;
    color: var(--muted);
    text-decoration: underline;
  }
  :focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 3px;
  }
</style>
