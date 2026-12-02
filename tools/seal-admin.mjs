#!/usr/bin/env node
// Seals the admin GitHub token under a 6-digit PIN -> assets/admin-seal.json
//
//   RENTAL_ADMIN_PIN=123456 RENTAL_ADMIN_GH_TOKEN=github_pat_... node tools/seal-admin.mjs [--out path] [--verify]
//
// Encryption: PBKDF2-SHA256 (1,000,000 iterations, random 16-byte salt) -> AES-256-GCM
// (random 12-byte IV, AAD "raqam-admin-v1"). The same parameters are used by assets/admin.js
// in the browser (WebCrypto). Wrong PIN => AES-GCM authentication fails => nothing decrypts.
// The PIN and token are only read from the environment and are never printed.
import { webcrypto as crypto } from 'node:crypto';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ITER = 1_000_000;
export const AAD = 'raqam-admin-v1';
const REPO = 'Kh786-m/raqam-wahed-rental';

const b64 = (u8) => Buffer.from(u8).toString('base64');

export async function seal(pin, token, { repo = REPO, branch = 'main', iter = ITER } = {}) {
  const enc = new TextEncoder();
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const base = await crypto.subtle.importKey('raw', enc.encode(pin), 'PBKDF2', false, ['deriveKey']);
  const key = await crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: iter }, base,
    { name: 'AES-GCM', length: 256 }, false, ['encrypt']);
  const plain = enc.encode(JSON.stringify({ token, repo, branch }));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(AAD) }, key, plain));
  return { v: 1, configured: true, kdf: 'PBKDF2-SHA256', iter, alg: 'AES-256-GCM', salt: b64(salt), iv: b64(iv), ct: b64(ct) };
}

async function main() {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf('--out');
  const here = dirname(fileURLToPath(import.meta.url));
  const out = resolve(outIdx >= 0 ? args[outIdx + 1] : resolve(here, '../assets/admin-seal.json'));
  const pin = process.env.RENTAL_ADMIN_PIN;
  const token = process.env.RENTAL_ADMIN_GH_TOKEN;
  if (!pin || !token) {
    console.error('Missing env: set RENTAL_ADMIN_PIN and RENTAL_ADMIN_GH_TOKEN (values are never printed).');
    process.exit(2);
  }
  if (!/^\d{6}$/.test(pin)) { console.error('PIN must be exactly 6 digits.'); process.exit(2); }
  if (!/^github_pat_[A-Za-z0-9_]{20,}$/.test(token) && process.env.ALLOW_ANY_TOKEN !== '1') {
    console.error('Token must be a fine-grained personal access token (github_pat_...). Refusing anything else.');
    process.exit(2);
  }
  if (args.includes('--verify')) {
    const r = await fetch(`https://api.github.com/repos/${REPO}`, { headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json' } });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.permissions || !j.permissions.push) { console.error(`Token check failed (HTTP ${r.status}): needs write access to ${REPO}.`); process.exit(3); }
    console.log('Token can push to', REPO);
  }
  const blob = await seal(pin, token);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(blob, null, 1) + '\n');
  console.log('Sealed ->', out);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1])) main();
