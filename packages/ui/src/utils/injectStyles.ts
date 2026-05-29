/**
 * Dynamically injects CSS styles into document.head exactly once.
 *
 * This provides a zero-config, highly-portable styling solution for the JEIP UI
 * library without requiring runtime CSS loaders or heavy CSS-in-JS libraries.
 * It is fully server-side rendering (SSR) safe and prevents duplicate stylesheets.
 */
let stylesInjected = false;

export function injectStyles(): void {
  if (typeof document === "undefined" || stylesInjected) {
    return;
  }

  const css = `
    /* Shimmer Animation for Loading Skeleton */
    @keyframes jeip-shimmer {
      0% {
        background-position: -200% 0;
      }
      100% {
        background-position: 200% 0;
      }
    }

    .jeip-skeleton {
      background: linear-gradient(90deg, #F4F5F7 25%, #E3E4E6 50%, #F4F5F7 75%);
      background-size: 200% 100%;
      animation: jeip-shimmer 1.5s infinite linear;
      border-radius: 3px;
      display: inline-block;
      width: 100%;
    }

    /* Pulsing Animation for ScoreRing pending dot */
    @keyframes jeip-pulse {
      0% {
        transform: scale(0.95);
        box-shadow: 0 0 0 0 rgba(0, 82, 204, 0.7);
      }
      70% {
        transform: scale(1);
        box-shadow: 0 0 0 8px rgba(0, 82, 204, 0);
      }
      100% {
        transform: scale(0.95);
        box-shadow: 0 0 0 0 rgba(0, 82, 204, 0);
      }
    }

    .jeip-pulsing-dot {
      width: 8px;
      height: 8px;
      background-color: #0052CC;
      border-radius: 50%;
      display: inline-block;
      animation: jeip-pulse 2s infinite;
    }

    /* SVG Circle Transitions for ScoreRing */
    .jeip-score-ring-circle {
      transition: stroke-dashoffset 0.6s ease-in-out;
    }

    /* Metric Tile interactive states */
    .jeip-metric-tile {
      background: #FFFFFF;
      border: 1px solid #DFE1E6;
      border-radius: 4px;
      padding: 8px 12px;
      transition: transform 0.15s ease, box-shadow 0.15s ease;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 4px;
      user-select: none;
    }

    .jeip-metric-tile:hover {
      transform: translateY(-1px);
      box-shadow: 0 2px 6px rgba(9, 30, 66, 0.08);
      border-color: #C1C7D0;
    }

    /* Suggestion Card Accordion Styles */
    .jeip-suggestion-card {
      border: 1px solid #DFE1E6;
      border-radius: 4px;
      background: #FFFFFF;
      margin-bottom: 8px;
      overflow: hidden;
      transition: box-shadow 0.2s ease;
    }

    .jeip-suggestion-card:hover {
      box-shadow: 0 1px 4px rgba(9, 30, 66, 0.08);
    }

    .jeip-suggestion-header {
      padding: 12px 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      cursor: pointer;
      background: #FFFFFF;
      user-select: none;
      transition: background 0.15s ease;
    }

    .jeip-suggestion-header:hover {
      background: #F4F5F7;
    }

    .jeip-suggestion-content {
      border-top: 1px solid #DFE1E6;
      background: #F4F5F7;
      transition: max-height 0.3s ease-in-out;
      overflow: hidden;
    }

    /* Diff panel rendering */
    .jeip-diff-container {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      padding: 12px 16px;
    }

    @media (max-width: 600px) {
      .jeip-diff-container {
        grid-template-columns: 1fr;
      }
    }

    .jeip-diff-panel {
      border-radius: 3px;
      padding: 8px 12px;
      font-size: 13px;
      line-height: 1.4;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .jeip-diff-original {
      background-color: #FFEBEB;
      color: #BF2600;
      border-left: 3px solid #DE350B;
    }

    .jeip-diff-suggested {
      background-color: #E3FCEF;
      color: #006644;
      border-left: 3px solid #36B37E;
    }

    /* Duplicate Match Rows */
    .jeip-duplicate-item {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 12px 16px;
      border-bottom: 1px solid #DFE1E6;
      transition: background-color 0.15s ease;
    }

    .jeip-duplicate-item:last-child {
      border-bottom: none;
    }

    .jeip-duplicate-item:hover {
      background-color: #F4F5F7;
    }

    /* Trend Chart Tooltip */
    .jeip-chart-tooltip {
      position: absolute;
      background: #172B4D;
      color: #FFFFFF;
      padding: 6px 10px;
      border-radius: 3px;
      font-size: 11px;
      pointer-events: none;
      box-shadow: 0 4px 8px rgba(9, 30, 66, 0.16);
      z-index: 100;
      transition: opacity 0.15s ease, transform 0.15s ease;
      transform: translate(-50%, -100%);
      margin-top: -8px;
    }

    /* Focus rings for Accessibility */
    .jeip-focusable:focus-visible {
      outline: 2px solid #4C9AFF;
      outline-offset: 1px;
    }
  `;

  const styleElement = document.createElement("style");
  styleElement.setAttribute("type", "text/css");
  styleElement.setAttribute("data-jeip-ui", "true");
  styleElement.appendChild(document.createTextNode(css));
  document.head.appendChild(styleElement);

  stylesInjected = true;
}
