import type { QueueViewModel } from "../lib/dashboard-view-model.ts";

export function renderRemediationQueue(queue: QueueViewModel): string {
  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">${escapeHtml(queue.modeLabel)}</p>
          <h2>${escapeHtml(queue.heading)}</h2>
        </div>
        <p class="panel-copy">${escapeHtml(queue.summary)}</p>
      </div>
      <ol class="queue-list">
        ${queue.items
          .map(
            (item, index) => `
              <li class="queue-item">
                <div class="queue-item__rank">${index + 1}</div>
                <div class="queue-item__body">
                  <button
                    type="button"
                    class="finding-selector queue-selector"
                    data-finding-select="${escapeHtml(item.findingId)}"
                    aria-pressed="${item.isTopPriority ? "true" : "false"}"
                  >
                    <div class="queue-item__header">
                      <h3>${escapeHtml(item.title)}</h3>
                      <span class="queue-score">Score ${item.score}</span>
                    </div>
                    <p>${escapeHtml(item.reason)}</p>
                    <dl class="queue-stats">
                      <div>
                        <dt>Severity</dt>
                        <dd>${item.severity}</dd>
                      </div>
                      <div>
                        <dt>Impact</dt>
                        <dd>${item.businessImpact}</dd>
                      </div>
                      <div>
                        <dt>Effort</dt>
                        <dd>${item.estimatedEffort}</dd>
                      </div>
                      <div>
                        <dt>Controls</dt>
                        <dd>${item.controlCount}</dd>
                      </div>
                    </dl>
                  </button>
                </div>
              </li>
            `,
          )
          .join("")}
      </ol>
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
