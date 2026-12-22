// SPDX-License-Identifier: MIT
"use strict";
// One record per session. Network links and persistent stores share the same
// bytes. Only the text-only WebView method channel needs base64.
const BettyCompact = (() => {
  const mime = "application/vnd.betty.scene.v1";
  const limit = 524288;
  const utf8 = new TextEncoder();
  const text = new TextDecoder("utf-8", { fatal: true });
  function check(ok) {
    if (!ok) throw Error("Invalid or oversized BETTY record");
  }
  function base64(bytes) {
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192)
      binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(binary);
  }
  function binary(s) {
    check(typeof s === "string" && s.length <= 4 * Math.ceil(limit / 3));
    return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  }
  // Mirror protocol/control_wire.c. An untouched send encodes as zero,
  // including raw cross-unit sends. Use a literal row for extended fields.
  const baseline = (i, j) => Math.floor(i / 12) === Math.floor(j / 12) ? 1024 : 3072;
  function packRow(row, source) {
    const n = row.length;
    check(Array.isArray(row) && n > 0 && n <= 72 && !(n % 12) &&
      Number.isInteger(source) && source >= 0 && source < n);
    const bytes = new Uint8Array(n * 3 / 2);
    let previous;
    for (let j = 0, p = 0; j < n; j++) {
      const s = row[j], q = Math.round(s.level * 10);
      if (Object.keys(s).length !== 3 || typeof s.raw !== "boolean" ||
          typeof s.pre !== "boolean" || q < -800 || q > 100 || q / 10 !== s.level) return null;
      const code = ((q + 800) | (+s.pre << 10) | (+s.raw << 11)) ^ baseline(source, j);
      if (j & 1) {
        bytes[p++] = previous;
        bytes[p++] = (previous >> 8) | (code << 4);
        bytes[p++] = code >> 4;
      } else previous = code;
    }
    return bytes;
  }
  function unpackRow(bytes, source, n) {
    check(bytes instanceof Uint8Array && n > 0 && n <= 72 && !(n % 12) &&
      Number.isInteger(source) && source >= 0 && source < n && bytes.length === n * 3 / 2);
    return Array.from({length: n}, (_, j) => {
      const p = Math.floor(j / 2) * 3;
      const bits = j & 1 ? (bytes[p + 1] >> 4) | (bytes[p + 2] << 4)
        : bytes[p] | ((bytes[p + 1] & 15) << 8);
      const code = bits ^ baseline(source, j);
      check((code & 1023) <= 900);
      return { level: ((code & 1023) - 800) / 10, pre: !!(code & 1024), raw: !!(code & 2048) };
    });
  }
  async function bounded(stream) {
    const reader = stream.getReader(), chunks = [];
    let size = 0;
    try {
      for (;;) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        check(size <= limit);
        chunks.push(value);
      }
    } catch (error) {
      await reader.cancel().catch(() => {});
      throw error;
    } finally {
      reader.releaseLock();
    }
    const bytes = new Uint8Array(size);
    let p = 0;
    for (const part of chunks) { bytes.set(part, p); p += part.length; }
    return bytes;
  }
  function channels(body) {
    const s = body?.scene;
    check(body?.version === 1 && Number.isInteger(s?.count) && s.count >= 1 && s.count <= 6 &&
      Array.isArray(s.units) && s.units.length === s.count &&
      s.units.every((u) => Array.isArray(u.channels) && u.channels.length === 12));
    return s.units.flatMap((u) => u.channels);
  }
  async function encode(body) {
    const all = channels(body), rows = [];
    let i = 0, length = 0;
    const units = body.scene.units.map((u) => ({ ...u, channels: u.channels.map((c) => {
      check(c.sends.length === all.length);
      const row = packRow(c.sends, i++);
      if (!row) return c;
      if (!row.some(Boolean)) return { ...c, sends: 0 };
      rows.push(row);
      length += row.length;
      return { ...c, sends: null };
    }) }));
    const header = utf8.encode(JSON.stringify({ ...body, scene: { ...body.scene, units } }) + "\n");
    check(header.length + length <= limit);
    const payload = new Blob([header, ...rows]);
    const compressed = await bounded(payload.stream().pipeThrough(new CompressionStream("deflate")));
    check(compressed.length < limit);
    const record = new Uint8Array(1 + compressed.length);
    record[0] = 1;
    record.set(compressed, 1);
    return record;
  }
  async function decode(bytes) {
    check(bytes instanceof Uint8Array && bytes.length <= limit && bytes[0] === 1);
    const stream = new Blob([bytes.subarray(1)]).stream();
    const raw = await bounded(stream.pipeThrough(new DecompressionStream("deflate")));
    const end = raw.indexOf(10);
    check(end > 0);
    const body = JSON.parse(text.decode(raw.subarray(0, end)));
    const all = channels(body), width = all.length * 3 / 2;
    let p = end + 1;
    all.forEach((c, i) => {
      if (c.sends === null) {
        c.sends = unpackRow(raw.subarray(p, p + width), i, all.length);
        p += width;
      } else if (c.sends === 0) c.sends = unpackRow(new Uint8Array(width), i, all.length);
      else check(Array.isArray(c.sends) && c.sends.length === all.length);
    });
    check(p === raw.length);
    return body;
  }
  const metadata = "application/vnd.betty.metadata.v1";
  async function readMetadata(bytes) {
    check(bytes instanceof Uint8Array && bytes.length <= limit && bytes[0] === 1);
    const stream = new Blob([bytes.subarray(1)]).stream();
    const raw = await bounded(stream.pipeThrough(new DecompressionStream("deflate")));
    return JSON.parse(text.decode(raw));
  }
  return Object.freeze({mime, metadata, readMetadata, encode, decode, packRow, unpackRow, base64, binary, bounded});
})();
