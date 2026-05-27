import type { NextActionViewModel } from "../lib/dashboard-view-model.ts";

export function renderRuntimeStatus(actions: NextActionViewModel[]): string {
  return `
    <section class="panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Recommended next actions</p>
          <h2>Highest-lift moves right now</h2>
        </div>
        <p class="panel-copy">This section is wired to the backend summary today and can expand into plan approval and tool execution later.</p>
      </div>
      <ul class="action-list">
        ${actions
          .map(
            (action) => `
              <li class="action-item">
                <div>
                  <strong>${escapeHtml(action.action)}</strong>
                  <p>${escapeHtml(action.findingLabel)}</p>
                </div>
                <span class="action-lift">+${action.projectedScoreLift}</span>
              </li>
            `,
          )
          .join("")}
      </ul>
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
