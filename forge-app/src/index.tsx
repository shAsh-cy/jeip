import React from "react";
import ReactDOM from "react-dom";

/**
 * JEIP Issue Panel — entry point for the Forge Custom UI.
 *
 * This component mounts inside an iframe hosted by Atlassian.
 * @forge/bridge handles communication with the Jira host.
 */
function App(): React.ReactElement {
  return (
    <div
      style={{
        fontFamily:
          '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        padding: "16px",
        color: "#172B4D",
      }}
    >
      <h2>JEIP Panel — loading</h2>
      <p>Engineering Intelligence is initialising…</p>
    </div>
  );
}

ReactDOM.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
  document.getElementById("root")
);
