const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

console.log("⚙️ Starting Atlassian Forge Custom UI bundle pipeline...");

// Module manifest: each entry maps a Forge resource key to its source entry point.
// Adding a new module only requires appending to this array — Open/Closed.
const modules = [
  {
    name: "jeip-panel",
    entryPoint: "src/index.tsx",
    title: "Jira Engineering Intelligence Platform",
  },
  {
    name: "jeip-dashboard",
    entryPoint: "src/AnalyticsDashboard.tsx",
    title: "Engineering Intelligence Dashboard",
  },
];

for (const mod of modules) {
  const buildDir = path.join(__dirname, "static", mod.name, "build");

  // 1. Ensure target build directories exist
  try {
    fs.mkdirSync(buildDir, { recursive: true });
    console.log(`✅ [${mod.name}] Build directory verified at: ${buildDir}`);
  } catch (err) {
    console.error(`❌ [${mod.name}] Failed to create build directories:`, err);
    process.exit(1);
  }

  // 2. Generate standard SPA HTML container
  const htmlContent = `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>${mod.title}</title>
  </head>
  <body style="margin: 0; padding: 0; background: transparent;">
    <div id="root"></div>
    <script src="index.js"></script>
  </body>
</html>`;

  try {
    fs.writeFileSync(path.join(buildDir, "index.html"), htmlContent);
    console.log(`✅ [${mod.name}] HTML asset container created.`);
  } catch (err) {
    console.error(`❌ [${mod.name}] Failed to write HTML container:`, err);
    process.exit(1);
  }

  // 3. Bundle source TypeScript using esbuild for optimal loading performance inside the Forge iframe
  try {
    console.log(`🚀 [${mod.name}] Bundling JavaScript modules with esbuild...`);
    execSync(
      `npx esbuild ${mod.entryPoint} --bundle --minify --platform=browser --target=es2020 --outfile=static/${mod.name}/build/index.js`,
      { stdio: "inherit" }
    );
    console.log(`🎉 [${mod.name}] Forge Custom UI built and bundled successfully!`);
  } catch (err) {
    console.error(`❌ [${mod.name}] Bundling failed:`, err);
    process.exit(1);
  }
}

console.log("\n✅ All Forge modules built successfully.");

