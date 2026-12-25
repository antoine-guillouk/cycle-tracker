<script lang="ts">
  import type { CycleDashboard } from "./lib/dashboard";
  import {
    PHASE_DEFINITIONS,
    PREDICTED_TEXT,
    daysText,
    formatRange,
    lateText,
    nextPeriodText,
    ringDescription,
    ringPhaseLabel,
  } from "./lib/labels";
  import { RING, type RingPhase } from "./lib/ring";

  let { d }: { d: CycleDashboard } = $props();

  // Hover and keyboard focus highlight an arc for as long as they last; a click or tap pins the
  // highlight (touch has no hover), and clicking again lets it go.
  let hovered = $state<RingPhase | null>(null);
  let pinned = $state<RingPhase | null>(null);
  const active = $derived(hovered ?? pinned);

  const PHASES: RingPhase[] = ["menstrual", "follicular", "fertile", "luteal", "unknown"];

  function toggle(phase: RingPhase): void {
    pinned = pinned === phase ? null : phase;
  }

  // The definition window of a "?" works the same way: hover or focus opens it, a click or tap pins
  // it, and a second click or Escape closes it. Only one is open at a time.
  let helpHover = $state<RingPhase | null>(null);
  let helpPinned = $state<RingPhase | null>(null);
  const helpOpen = $derived(helpHover ?? helpPinned);

  function toggleHelp(phase: RingPhase): void {
    helpPinned = helpPinned === phase ? null : phase;
  }

  function closeHelpOnEscape(event: KeyboardEvent): void {
    if (event.key !== "Escape") return;
    helpHover = null;
    helpPinned = null;
  }
</script>

<svelte:window onkeydown={closeHelpOnEscape} />

<section class="cycle" aria-label="Cycle en cours">
  <div class="ring-wrap">
    <svg viewBox={`0 0 ${RING.size} ${RING.size}`} role="img" aria-label={ringDescription(d)}>
      {#if d.cyclePredicted}
        <defs>
          {#each PHASES as phase (phase)}
            <pattern
              id={`hatch-${phase}`}
              width="7"
              height="7"
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <rect width="7" height="7" class={`tint p-${phase}`} />
              <line x1="0" y1="0" x2="0" y2="7" stroke-width="2.5" class={`stripe p-${phase}`} />
            </pattern>
          {/each}
        </defs>
      {/if}

      <path d={d.ring.overflowTrack} class="overflow-track" />
      {#if d.ring.overflowTravelled}
        <path d={d.ring.overflowTravelled} class="overflow-travelled" />
      {/if}

      {#each d.ring.arcs as arc (arc.phase)}
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <g
          class:dim={active !== null && active !== arc.phase}
          onmouseenter={() => (hovered = arc.phase)}
          onmouseleave={() => (hovered = null)}
        >
          <path
            d={arc.path}
            class={`arc p-${arc.phase}`}
            class:solid={!d.cyclePredicted}
            stroke={d.cyclePredicted ? `url(#hatch-${arc.phase})` : undefined}
            stroke-width={RING.strokeWidth}
            stroke-linecap="round"
            fill="none"
          />
          <!-- A wider, invisible stroke makes the thin arc easy to hover. -->
          <path
            d={arc.path}
            stroke="transparent"
            stroke-width={RING.strokeWidth + 14}
            stroke-linecap="round"
            fill="none"
          />
        </g>
      {/each}

      <circle
        class="halo"
        cx={d.ring.marker.x}
        cy={d.ring.marker.y}
        r={RING.markerRadius}
      />
      <circle
        class="marker-ring"
        cx={d.ring.marker.x}
        cy={d.ring.marker.y}
        r={RING.markerRadius + 2}
      />
      <circle class="marker" cx={d.ring.marker.x} cy={d.ring.marker.y} r={RING.markerRadius} />
    </svg>

    <div class="centre" aria-hidden="true">
      <span class="centre-label">Jour</span>
      <span class="centre-day">{d.cycleDay}</span>
      <span class="centre-phase">
        {#if d.phase}<span class={`dot p-${d.phase}`}></span>{/if}
        {ringPhaseLabel(d.phase)}
      </span>
    </div>
  </div>

  <div class="side">
    <div class="countdown">
      {#if d.lateByDays > 0}
        <p class="next">{lateText(d.lateByDays)}</p>
      {:else if d.nextPeriod}
        <p class="next">{nextPeriodText(d.nextPeriod.inDays, d.nextPeriod.date)}</p>
      {/if}
      {#if d.cyclePredicted}
        <p class="predicted">
          <span class="swatch predicted-swatch p-menstrual" aria-hidden="true"></span>
          {PREDICTED_TEXT}
        </p>
      {/if}
    </div>

    <div class="legend-block">
      <p class="legend-title">Cycle de {daysText(d.ring.length)}</p>
      <ul class="legend">
        {#each d.ring.arcs as arc (arc.phase)}
          <li class="item">
            <button
              type="button"
              class="row"
              class:current={active === arc.phase}
              aria-pressed={pinned === arc.phase}
              onmouseenter={() => (hovered = arc.phase)}
              onmouseleave={() => (hovered = null)}
              onfocus={() => (hovered = arc.phase)}
              onblur={() => (hovered = null)}
              onclick={() => toggle(arc.phase)}
            >
              <span
                class={`swatch p-${arc.phase}`}
                class:predicted-swatch={d.cyclePredicted}
                aria-hidden="true"
              ></span>
              <span class="row-text">
                <span class="row-name">{ringPhaseLabel(arc.phase)}</span>
                <span class="row-dates">
                  {formatRange(arc.firstDate, arc.lastDate)} · {daysText(arc.days)}
                </span>
              </span>
            </button>
            <!-- A separate button: a button cannot contain another one. -->
            <button
              type="button"
              class="help"
              aria-label={`Définition : ${ringPhaseLabel(arc.phase)}`}
              aria-describedby={`help-${arc.phase}`}
              onmouseenter={() => (helpHover = arc.phase)}
              onmouseleave={() => (helpHover = null)}
              onfocus={() => (helpHover = arc.phase)}
              onblur={() => (helpHover = null)}
              onclick={() => toggleHelp(arc.phase)}
            >
              ?
            </button>
            <p class="tooltip" class:open={helpOpen === arc.phase} role="tooltip" id={`help-${arc.phase}`}>
              {PHASE_DEFINITIONS[arc.phase]}
            </p>
          </li>
        {/each}
      </ul>
    </div>
  </div>
</section>

<style>
  p {
    margin: 0;
  }
  .cycle {
    display: grid;
    gap: 32px;
    width: 100%;
    align-items: center;
  }
  @media (min-width: 760px) {
    .cycle {
      grid-template-columns: minmax(0, 360px) minmax(0, 1fr);
      gap: 56px;
    }
  }

  /* Phase colours, one class per phase. */
  .p-menstrual {
    --c: var(--phase-menstrual);
  }
  .p-follicular {
    --c: var(--phase-follicular);
  }
  .p-fertile {
    --c: var(--phase-fertile);
  }
  .p-luteal {
    --c: var(--phase-luteal);
  }
  .p-unknown {
    --c: var(--phase-unknown);
  }

  .ring-wrap {
    position: relative;
    width: min(100%, 360px);
    aspect-ratio: 1;
    margin-inline: auto;
    container-type: inline-size;
  }
  svg {
    display: block;
    width: 100%;
    height: 100%;
    overflow: visible;
  }
  .arc.solid {
    stroke: var(--c);
  }
  g {
    transition: opacity 0.25s ease;
  }
  g.dim {
    opacity: 0.28;
  }
  .tint {
    fill: var(--c);
    fill-opacity: 0.2;
  }
  .stripe {
    stroke: var(--c);
  }

  .overflow-track,
  .overflow-travelled {
    fill: none;
    stroke-width: 3;
    stroke-linecap: round;
    stroke-dasharray: 0.1 9;
  }
  .overflow-track {
    stroke: var(--track);
  }
  .overflow-travelled {
    stroke: var(--muted);
  }

  .marker-ring {
    fill: var(--surface);
  }
  .marker {
    fill: var(--text);
  }
  .halo {
    fill: var(--text);
    opacity: 0.18;
    transform-box: fill-box;
    transform-origin: center;
    animation: pulse 2.8s ease-out infinite;
  }
  @keyframes pulse {
    0% {
      transform: scale(1);
      opacity: 0.3;
    }
    100% {
      transform: scale(2.4);
      opacity: 0;
    }
  }

  .centre {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 18%;
    pointer-events: none;
  }
  .centre-label {
    font-size: 4.4cqw;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
  }
  .centre-day {
    font-size: 25cqw;
    line-height: 1;
    font-weight: 300;
    letter-spacing: -0.02em;
  }
  .centre-phase {
    margin-top: 2cqw;
    display: inline-flex;
    align-items: center;
    gap: 1.8cqw;
    font-size: 5.6cqw;
    font-weight: 600;
  }
  .dot {
    width: 2.6cqw;
    height: 2.6cqw;
    border-radius: 50%;
    background: var(--c);
    flex: none;
  }

  .side {
    display: flex;
    flex-direction: column;
    gap: 28px;
    min-width: 0;
  }
  .next {
    font-size: 1.375rem;
    line-height: 1.3;
    font-weight: 500;
    text-wrap: balance;
  }
  .predicted {
    margin-top: 10px;
    display: flex;
    align-items: center;
    gap: 10px;
    color: var(--muted);
  }
  .legend-title {
    margin-bottom: 8px;
    font-size: 0.8125rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted);
  }
  .legend {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .row {
    all: unset;
    box-sizing: border-box;
    display: flex;
    align-items: center;
    gap: 14px;
    width: 100%;
    padding: 10px 12px;
    border-radius: 14px;
    cursor: pointer;
    transition: background-color 0.2s ease;
  }
  .row:hover,
  .row.current {
    background: color-mix(in srgb, var(--text) 6%, transparent);
  }
  .row:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 1px;
  }
  .item {
    position: relative;
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .item .row {
    flex: 1;
    width: auto;
    min-width: 0;
  }
  .help {
    all: unset;
    box-sizing: border-box;
    flex: none;
    display: grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border: 1px solid var(--muted);
    border-radius: 50%;
    color: var(--muted);
    font-size: 0.8125rem;
    font-weight: 600;
    cursor: help;
    transition: background-color 0.2s ease;
  }
  .help:hover {
    background: color-mix(in srgb, var(--text) 6%, transparent);
    color: var(--text);
  }
  .help:focus-visible {
    outline: 2px solid var(--text);
    outline-offset: 2px;
  }
  /* The window sits under its row, from the right edge so it stays inside the card. It is always in
     the page (so aria-describedby always finds it) and only shown while open. */
  .tooltip {
    position: absolute;
    right: 0;
    top: calc(100% + 4px);
    z-index: 10;
    width: max-content;
    max-width: min(260px, 100%);
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: var(--surface);
    box-shadow: var(--shadow);
    font-size: 0.9375rem;
    line-height: 1.4;
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
    transition:
      opacity 0.15s ease,
      visibility 0.15s;
  }
  .tooltip.open {
    opacity: 1;
    visibility: visible;
  }
  /* The last row opens its window upward, so it never hangs below the card. */
  .item:last-child .tooltip {
    top: auto;
    bottom: calc(100% + 4px);
  }
  .row-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .row-name {
    font-weight: 600;
  }
  .row-dates {
    color: var(--muted);
    font-size: 0.9375rem;
  }
  .swatch {
    flex: none;
    width: 14px;
    height: 14px;
    border-radius: 5px;
    background: var(--c);
  }
  /* A predicted cycle is hatched, in the swatches as on the ring. */
  .swatch.predicted-swatch {
    background:
      repeating-linear-gradient(45deg, var(--c) 0 2px, transparent 2px 5px),
      color-mix(in srgb, var(--c) 20%, transparent);
  }

  @media (prefers-reduced-motion: reduce) {
    .halo {
      animation: none;
      transform: scale(1.7);
      opacity: 0.15;
    }
    g,
    .row,
    .help,
    .tooltip {
      transition: none;
    }
  }
</style>
