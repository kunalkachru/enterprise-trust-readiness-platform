import type { ScorecardItemViewModel } from "../lib/dashboard-view-model.ts";

export function renderReadinessScorecard(items: ScorecardItemViewModel[]): string {
  return `
    <section class="panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Scorecard</p>
          <h2>Supporting readiness signals</h2>
        </div>
        <p class="panel-copy">The hero score stays broad. The scorecard exposes which dimension is dragging readiness down.</p>
      </div>
      <div class="scorecard-grid">
        ${items
          .map(
            (item) => `
              <article class="score-tile score-tile--${item.tone}">
                <p>${item.label}</p>
                <strong>${item.value}</strong>
                <span>${item.caption}</span>
              </article>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}
