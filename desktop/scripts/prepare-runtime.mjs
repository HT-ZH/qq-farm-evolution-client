import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const DESKTOP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const REPO = path.resolve(DESKTOP, '..');
const UPSTREAM = path.join(REPO, 'vendor', 'evolution');
const STAMP = Date.now().toString(36);
const RUNTIME_BASE = path.join(REPO, '.tmp');

function upstreamHead() {
  try {
    return execFileSync('git', ['-C', UPSTREAM, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
  } catch {
    return '';
  }
}

const SOURCE_HEAD = upstreamHead();

function findReusableRuntime() {
  if (!fs.existsSync(RUNTIME_BASE) || !SOURCE_HEAD) return null;
  const dirs = fs.readdirSync(RUNTIME_BASE).filter((name) => name.startsWith('runtime-')).sort();
  for (let i = dirs.length - 1; i >= 0; i -= 1) {
    const candidate = path.join(RUNTIME_BASE, dirs[i]);
    const marker = path.join(candidate, '.source-head');
    const built = path.join(candidate, 'evolution', 'web', 'dist', 'index.html');
    if (fs.existsSync(marker) && fs.readFileSync(marker, 'utf8').trim() === SOURCE_HEAD && fs.existsSync(built)) {
      return candidate;
    }
  }
  return null;
}

const TMP = findReusableRuntime() || path.join(RUNTIME_BASE, `runtime-${STAMP}`);
const RES_NAME = process.env.TAURI_RESOURCE_DIR || 'resources-v3';
const RES = path.join(DESKTOP, 'src-tauri', RES_NAME);
process.env.CI = 'true';
const NODE_VERSION = '22.23.4';

function nodeTarget() {
  const arch = process.arch === 'arm64' ? 'arm64' : 'x64';
  if (process.platform === 'win32') {
    return { os: 'win', arch: 'x64', ext: 'zip', exe: 'node.exe' };
  }
  if (process.platform === 'darwin') {
    return { os: 'darwin', arch, ext: 'tar.gz', exe: 'bin/node' };
  }
  if (process.platform === 'linux') {
    return { os: 'linux', arch: 'x64', ext: 'tar.xz', exe: 'bin/node' };
  }
  throw new Error(`暂不支持的平台：${process.platform}`);
}

const NODE_TARGET = nodeTarget();
const NODE_DIR_NAME = `node-v${NODE_VERSION}-${NODE_TARGET.os}-${NODE_TARGET.arch}`;
const NODE_ZIP = `${NODE_DIR_NAME}.${NODE_TARGET.ext}`;
const NODE_URL = `https://nodejs.org/dist/v${NODE_VERSION}/${NODE_ZIP}`;
const PM = process.platform === 'win32' ? 'corepack.cmd' : 'corepack';

function run(cmd, args, cwd, useShell = process.platform === 'win32') {
  console.log(`\n> ${cmd} ${args.join(' ')}`);
  console.log(`  cwd: ${cwd}`);
  execFileSync(cmd, args, { cwd, stdio: 'inherit', shell: useShell });
}

function dirSize(start) {
  let total = 0;
  const stack = [start];
  while (stack.length) {
    const dir = stack.pop();
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) stack.push(full);
      else if (entry.isFile()) total += fs.statSync(full).size;
    }
  }
  return total;
}

function copyUpstream() {
  if (!fs.existsSync(path.join(UPSTREAM, 'core', 'client.js'))) {
    throw new Error(`上游 submodule 未初始化：${UPSTREAM}\n请先运行 git submodule update --init --recursive`);
  }

  if (fs.existsSync(path.join(TMP, 'evolution', 'web', 'dist', 'index.html'))) {
    console.log(`复用已准备好的运行目录：${TMP}`);
    return;
  }

  fs.mkdirSync(TMP, { recursive: true });

  const excluded = new Set(['.git', 'node_modules', 'data', '.tmp', 'dist']);
  fs.cpSync(UPSTREAM, path.join(TMP, 'evolution'), {
    recursive: true,
    filter(src) {
      if (src === UPSTREAM) return true;
      const rel = path.relative(UPSTREAM, src);
      const parts = rel.split(path.sep);
      return !parts.some((part) => excluded.has(part));
    },
  });
  if (SOURCE_HEAD) fs.writeFileSync(path.join(TMP, '.source-head'), SOURCE_HEAD);
  console.log(`已复制上游源码到 ${path.join(TMP, 'evolution')}`);
}

function patchLoopback() {
  const file = path.join(TMP, 'evolution', 'core', 'src', 'controllers', 'admin.js');
  const code = fs.readFileSync(file, 'utf8');
  const from = 'app.listen(adminPort, "0.0.0.0"';
  const to = 'app.listen(adminPort, "127.0.0.1"';
  if (code.includes(to)) {
    console.log('已确认：管理面板仅监听 127.0.0.1');
    return;
  }
  if (!code.includes(from)) {
    throw new Error('未找到预期的监听代码，上游可能已变更，请人工核对 admin.js');
  }
  fs.writeFileSync(file, code.replace(from, to));
  console.log('已 Patch：管理面板仅监听 127.0.0.1');
}

function installAndBuild() {
  const root = path.join(TMP, 'evolution');
  if (fs.existsSync(path.join(root, 'web', 'dist', 'index.html'))
    && (fs.existsSync(path.join(root, 'node_modules')) || fs.existsSync(path.join(root, 'core', 'node_modules')))) {
    console.log('\n复用已安装依赖与已构建前端，跳过 install/build');
    return;
  }
  run(PM, ['pnpm', 'install', '--frozen-lockfile'], root);
  run(PM, ['pnpm', '-C', 'web', 'build'], root);
  run(PM, ['pnpm', 'prune', '--prod'], root);
  if (!fs.existsSync(path.join(root, 'web', 'dist', 'index.html'))) {
    throw new Error('前端构建失败：web/dist/index.html 不存在');
  }
  console.log('前端已构建，开发依赖已裁剪');
}

async function prepareNode() {
  const cache = path.join(REPO, '.tmp');
  const zipPath = path.join(cache, NODE_ZIP);
  const nodeDir = path.join(cache, 'node-dist');
  const nodeExe = path.join(nodeDir, NODE_DIR_NAME, NODE_TARGET.exe);

  if (!fs.existsSync(zipPath)) {
    console.log(`\n> 下载 Node ${NODE_VERSION}: ${NODE_URL}`);
    const response = await fetch(NODE_URL);
    if (!response.ok) throw new Error(`下载 Node 失败：HTTP ${response.status}`);
    fs.writeFileSync(zipPath, Buffer.from(await response.arrayBuffer()));
  } else {
    console.log(`\n> 复用已下载 Node: ${zipPath}`);
  }

  if (!fs.existsSync(nodeExe)) {
    fs.mkdirSync(nodeDir, { recursive: true });
    console.log(`> 解压 Node 到 ${nodeDir}`);
    if (process.platform === 'win32') {
      execFileSync(
        'powershell.exe',
        ['-NoProfile', '-NonInteractive', '-Command', `Expand-Archive -LiteralPath '${zipPath}' -DestinationPath '${nodeDir}' -Force`],
        { stdio: 'inherit' },
      );
    } else {
      execFileSync('tar', ['-xf', zipPath, '-C', nodeDir], { stdio: 'inherit' });
    }
  }
  if (!fs.existsSync(nodeExe)) throw new Error(`Node 可执行文件不存在：${nodeExe}`);
  return nodeExe;
}

function prepareFlatModules() {
  const dir = path.join(REPO, '.tmp', 'core-npm');
  fs.mkdirSync(dir, { recursive: true });
  fs.copyFileSync(
    path.join(TMP, 'evolution', 'core', 'package.json'),
    path.join(dir, 'package.json'),
  );
  if (!fs.existsSync(path.join(dir, 'node_modules', 'express'))) {
    const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
    run(npm, ['install', '--omit=dev', '--no-audit', '--no-fund'], dir);
  }
  console.log('扁平化生产依赖已就绪');
}

function collectResources(nodeExe) {
  const readyNode = path.join(RES, 'node', path.basename(nodeExe));
  const readyWeb = path.join(RES, 'evolution', 'web', 'dist', 'index.html');
  const readyModules = path.join(RES, 'evolution', 'core', 'node_modules', 'express');
  if (fs.existsSync(readyNode) && fs.existsSync(readyWeb) && fs.existsSync(readyModules)) {
    console.log(`复用已归集资源：${RES}`);
    return;
  }

  fs.mkdirSync(path.join(RES, 'node'), { recursive: true });
  const nodeDest = path.join(RES, 'node', path.basename(nodeExe));
  fs.copyFileSync(nodeExe, nodeDest);
  if (process.platform !== 'win32') fs.chmodSync(nodeDest, 0o755);

  // 只打包 core 源码 + 扁平化生产依赖 + 已构建前端，避免 pnpm 深层哈希路径
  const coreSrc = path.join(TMP, 'evolution', 'core');
  const coreDst = path.join(RES, 'evolution', 'core');
  fs.mkdirSync(coreDst, { recursive: true });
  fs.cpSync(coreSrc, coreDst, {
    recursive: true,
    filter(src) {
      if (src === coreSrc) return true;
      const rel = path.relative(coreSrc, src);
      const parts = rel.split(path.sep);
      return !parts.includes('node_modules') && !parts.includes('data') && rel !== 'package-lock.json';
    },
  });

  const flatModules = path.join(REPO, '.tmp', 'core-npm', 'node_modules');
  if (!fs.existsSync(flatModules)) {
    throw new Error(`缺少扁平化依赖：${flatModules}\n请先运行 npm install --omit=dev 生成`);
  }
  fs.cpSync(flatModules, path.join(coreDst, 'node_modules'), { recursive: true });

  fs.cpSync(
    path.join(TMP, 'evolution', 'web', 'dist'),
    path.join(RES, 'evolution', 'web', 'dist'),
    { recursive: true },
  );

  const mb = (n) => `${(n / 1024 / 1024).toFixed(1)} MB`;
  console.log(`\n资源目录：${RES}`);
  console.log(`  node      ${mb(dirSize(path.join(RES, 'node')))}`);
  console.log(`  evolution ${mb(dirSize(path.join(RES, 'evolution')))}`);
  console.log(`  合计      ${mb(dirSize(RES))}`);
}

console.log('=== 准备 Tauri 运行资源 ===');
copyUpstream();
patchLoopback();
installAndBuild();
const nodeExe = await prepareNode();
prepareFlatModules();
collectResources(nodeExe);
console.log('\n=== 完成，可以运行 npm run build ===');
