import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const source = await readFile(new URL('../src/main.jsx', import.meta.url), 'utf8');
const appStart = source.indexOf('function App(){');
const appSource = source.slice(appStart);

function isDeclaredOrImported(name) {
  const declaration = new RegExp(`\\b(?:function|class|const|let|var)\\s+${name}\\b`);
  const imported = new RegExp(
    `(?:^|\\n)\\s*import\\s+(?:\\{[^}]*\\b${name}\\b[^}]*\\}|${name}\\s*(?:,|from))`,
  );
  return declaration.test(source) || imported.test(source);
}

test('every page component rendered by App is declared or imported', () => {
  assert.notEqual(appStart, -1, 'App component should exist');
  const names = [...appSource.matchAll(/view\s*=\s*<([A-Z][A-Za-z0-9_]*)\b/g)]
    .map((match) => match[1]);
  const missing = [...new Set(names)].filter((name) => !isDeclaredOrImported(name));
  assert.deepEqual(missing, [], `Missing page components: ${missing.join(', ')}`);
});
