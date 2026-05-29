const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

console.log("⚙️ Starting Atlassian Forge Custom UI bundle pipeline...");

const buildDir = path.join(__dirname, "static", "jeip-panel", "build");

// 1. Ensure target build directories exist
try {
  fs.mkdirSync(buildDir, { recursive: true });
  console.log(`✅ Build directory verified at: ${buildDir}`);
} catch (err) {
  console.error("❌ Failed to create build directories:", err);
  process.exit(1);
}

// 2. Generate standard SPA HTML container
const htmlContent = `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Jira Engineering Intelligence Platform</title>
  </head>
  <body style="margin: 0; padding: 0; background: transparent;">
    <div id="root"></div>
    <script src="index.js"></script>
  </body>
</html>`;

try {
  fs.writeFileSync(path.join(buildDir, "index.html"), htmlContent);
  console.log("✅ HTML asset container created.");
} catch (err) {
  console.error("❌ Failed to write HTML container:", err);
  process.exit(1);
}

// 3. Bundle source TypeScript using esbuild for optimal loading performance inside the Forge iframe
try {
  console.log("🚀 Bundling JavaScript modules with esbuild...");
  execSync(
    "npx esbuild src/index.tsx --bundle --minify --platform=browser --target=es2020 --outfile=static/jeip-panel/build/index.js",
    { stdio: "inherit" }
  );
  console.log("🎉 Forge Custom UI built and bundled successfully!");
} catch (err) {
  console.error("❌ Bundling failed:", err);
  process.exit(1);
}
