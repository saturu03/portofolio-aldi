/**
 * Package Game_Final.sb3 into a real, playable HTML file with TurboWarp
 * Packager's Node API. No fake player, no JavaScript gameplay logic: the
 * Scratch project itself is embedded into the generated HTML.
 */

const fs = require('fs');
const path = require('path');
const Packager = require('@turbowarp/packager');

const ROOT = path.resolve(__dirname, '..');
const SB3_SOURCE = path.join(ROOT, 'game-development', 'hungry-shark', 'output', 'Game_Final.sb3');
const PLAYER_DIR = path.join(ROOT, 'public', 'games', 'hungry-shark', 'player');
const PLAYER_HTML = path.join(PLAYER_DIR, 'index.html');
const SB3_DOWNLOAD = path.join(ROOT, 'public', 'games', 'hungry-shark', 'Game_Final.sb3');

async function main() {
  if (!fs.existsSync(SB3_SOURCE)) {
    throw new Error(`SB3 not found: ${SB3_SOURCE}. Run build_sb3.py first.`);
  }

  const projectData = fs.readFileSync(SB3_SOURCE);
  const loadedProject = await Packager.loadProject(projectData);

  const packager = new Packager.Packager();
  packager.project = loadedProject;
  packager.options.target = 'html';
  packager.options.turbo = false;
  packager.options.compiler.enabled = false;
  packager.options.interpolation = false;
  packager.options.stageWidth = 480;
  packager.options.stageHeight = 360;
  packager.options.app.windowTitle = 'Hungry Shark';
  packager.options.appearance.background = '#1f242d';
  packager.options.appearance.foreground = '#ffffff';
  packager.options.appearance.accent = '#7cf03d';
  packager.options.loadingScreen.progressBar = true;
  packager.options.loadingScreen.text = 'Memuat Hungry Shark...';
  packager.options.controls.greenFlag.enabled = true;
  packager.options.controls.stopAll.enabled = true;
  packager.options.controls.fullscreen.enabled = true;
  packager.options.controls.pause.enabled = false;
  packager.options.monitors.variableColor = '#7cf03d';
  packager.options.custom.css =
    '.sc-canvas { box-shadow: 0 0 32px rgba(124,240,61,.22); }';

  const result = await packager.package();
  if (result.type !== 'text/html') {
    throw new Error(`Unexpected packaged type: ${result.type}`);
  }

  fs.mkdirSync(PLAYER_DIR, { recursive: true });
  fs.writeFileSync(PLAYER_HTML, result.data);
  fs.copyFileSync(SB3_SOURCE, SB3_DOWNLOAD);

  console.log(`Player written: ${PLAYER_HTML} (${fs.statSync(PLAYER_HTML).size} bytes)`);
  console.log(`SB3 copy written: ${SB3_DOWNLOAD}`);
}

main().catch((error) => {
  console.error('Packaging failed:', error);
  process.exit(1);
});
