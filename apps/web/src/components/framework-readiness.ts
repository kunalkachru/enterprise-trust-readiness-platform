import type { FrameworkReadinessViewModel } from "../lib/dashboard-view-model.ts";

export function renderFrameworkReadiness(
  heading: string,
  summary: string,
  frameworks: FrameworkReadinessViewModel[],
): string {
  return `
    <section class="panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Framework readiness</p>
          <h2>${escapeHtml(heading)}</h2>
        </div>
        <p class="panel-copy">${escapeHtml(summary)}</p>
      </div>
      <div class="framework-grid">
        ${frameworks
          .map(
            (framework) => `
              <article class="score-tile score-tile--${framework.tone}">
                <p>${escapeHtml(framework.framework)}</p>
                <strong>${framework.readinessScore}</strong>
                <span>${escapeHtml(framework.caption)}</span>
                <small>${escapeHtml(framework.focusArea)}</small>
              </article>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}

function escapeHtml(value: string | number): string {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
