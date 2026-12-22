// SPDX-License-Identifier: MIT
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runInThisContext } from "node:vm";
import { fileURLToPath } from "node:url";
import { deflateSync } from "node:zlib";

process.chdir(fileURLToPath(new URL("../../", import.meta.url)));
const code = name => readFileSync("control-ui/js/" + name + ".js", "utf8");
const wire = runInThisContext(code("control-wire") + "\nBettyControlWire");
const compact = runInThisContext(code("compact") + "\nBettyCompact");
const contract = JSON.parse(readFileSync("protocol/control-v1.json"));
assert.equal(wire.protocol, contract.command.protocol);
assert.equal(compact.mime, contract.record.mediaType);
assert.equal(compact.metadata, contract.metadata.mediaType);
const hex = bytes => Buffer.from(bytes).toString("hex");
const cases = [], verify = [];
function test(input, check) {
  cases.push(input);
  verify.push(check);
}

for (const id of [1, 2, 3, 4, 5, 6, 7, 8, 9, 127, 128, 16383, 16384, 0xffffffff]) {
  for (const revision of [0, 127, 128, 16384, 0xffffffff]) {
    for (const tag of [3, 4, 5]) {
      for (let arg = 1; arg <= (tag === 5 ? 1 : 12); ++arg) {
        const cmd = tag === 5 ? wire.encode(id, revision, "network.wiredOnly", {})
          : wire.encode(id, revision, "mix.mute", {slot: arg, muted: tag === 3});
        assert.ok(cmd.length >= 6 && cmd.length <= contract.limits.commandBytes);
        test("ff" + hex(cmd), line => {
          const [op, value, bytes] = line.split(" ");
          assert.equal(+op, tag);
          assert.equal(+value, arg);
          const data = Buffer.from(bytes, "hex");
          assert.deepEqual(wire.decode(data, id),
            {requestId: id, revision, status: id % 9, applied: id % 9 === 0});
          assert.throws(() => wire.decode(data, id + 1));
        });
      }
    }
  }
}
const bad = ["", "08011000", "0801100018", "080010001801", "080110001800",
  "08011000180d", "080110002800", "080110002802", "0801100018012002",
  "0801100018011802", "08810010001801", "100008011801", "080110003001",
  "0801100018013801", "08ffffffff1010001801", "00".repeat(15)];
for (const v of bad) test("ff" + v, line => assert.equal(line, "-"));
for (const bytes of ["080110001809","08011000188000","08011000180000","08810010001800"])
  assert.throws(() => wire.decode(Buffer.from(bytes, "hex"), 1));
assert.throws(() => wire.encode(1, 0, "network.wiredOnly", {path:"ethernet"}));
assert.throws(() => wire.encode(1, 0, "mix.mute", {muted: true, slot: 13}));

for (const count of [12, 24, 36, 48, 60, 72]) {
  for (let source = 0; source < count; ++source) {
    const row = Array.from({length: count}, (_, i) => ({
      level: (((source * count + i) % 901) - 800) / 10, pre: !!(i & 1), raw: !!(i & 2)
    }));
    const bytes = compact.packRow(row, source);
    const expected = row.map(s => (Math.round(s.level*10) + 800 +
      (+s.pre << 10) + (+s.raw << 11)).toString(16).padStart(3,"0")).join("");
    test(source.toString(16).padStart(2,"0") + hex(bytes), line => assert.equal(line, expected));
    assert.deepEqual(compact.unpackRow(bytes, source, count), row);
    bytes.fill(255, bytes.length - 2);
    test(source.toString(16).padStart(2,"0") + hex(bytes), line => assert.equal(line, "-"));
    assert.throws(() => compact.unpackRow(bytes, source, count));
  }
}

const tmp = mkdtempSync(join(tmpdir(), "betty-wire-"));
try {
  const exe = join(tmp, "wire.exe");
  const policy = "firmware/stm32/Policy", pb = "third_party/nanopb";
  execFileSync(process.env.CC || "gcc", ["-std=c11","-O2","-Wall","-Wextra","-Werror",
    "-Iprotocol", "-Iprotocol/generated", "-I" + policy, "-I" + pb, "protocol/tests/wire.c",
    "protocol/control_wire.c","protocol/generated/control_v1.pb.c", policy + "/control.c",
    ...["pb_common","pb_decode","pb_encode"].map(file => pb + "/" + file + ".c"), "-o", exe]);
  const output = execFileSync(exe, {input: cases.join("\n")+"\n",encoding:"utf8"}).trim().split(/\r?\n/);
  assert.equal(output.length, cases.length);
  output.forEach((line, i) => verify[i](line));
} finally {
  rmSync(tmp, {recursive:true,force:true});
}

// Identical session behavior over every carrier, including disconnects.
class Link extends EventTarget {
  protocol = wire.protocol;
  readyState = 1;
  send(bytes) { this.last = hex(bytes); }
  reply(bytes) { this.dispatchEvent(new MessageEvent("message", {data:Uint8Array.from(bytes).buffer})); }
  close() { this.readyState = 3; }
}
for (const path of contract.paths) {
  const socket = new Link();
  const session = wire.attach(socket, 14);
  const pending = session.send("mix.mute", {slot:3, muted:true});
  assert.equal(socket.last, "0801100e1803", path);
  await assert.rejects(session.send("network.wiredOnly", {}));
  socket.reply([8,1,16,15,24,0]);
  assert.ok((await pending).applied);
  const second = session.send("network.wiredOnly", {});
  assert.equal(socket.last, "0802100f2801");
  socket.reply([8,1,16,15,24,0]);
  await assert.rejects(second);
  await assert.rejects(session.send("network.wiredOnly", {}));
  const lost = new Link();
  const unknown = wire.attach(lost, 42).send("mix.mute", {slot:1, muted:true});
  lost.dispatchEvent(new Event("close"));
  await assert.rejects(unknown);
}
// Include default, non-default, sub-tenth and remembered levels in one record.
const snapshot = {version:1, group:{master:"b",members:["b"]}, scene:{
  count:1, notes:"Église · 返送", units:[{
    channels:Array.from({length:12}, () => ({
      sends:Array.from({length:12}, () => ({level:-80,pre:true,raw:false}))
    }))
  }]
}};
const channels = snapshot.scene.units[0].channels;
channels[0].sends[11] = { level:10, pre:false, raw:true };
channels[2].sends[7].previous = -3.1;
channels[4].sends[0].level = -1.235;
const original = structuredClone(snapshot);
const record = await compact.encode(snapshot);
assert.deepEqual(snapshot, original);
assert.deepEqual(await compact.decode(record), original);
assert.deepEqual(await compact.decode(compact.binary(compact.base64(record))), original);
await assert.rejects(compact.decode(record.slice(0, -1)));
await assert.rejects(compact.decode(Uint8Array.of(2, ...record.slice(1))));
const oversized = deflateSync(Buffer.alloc(contract.limits.sessionBytes + 1));
await assert.rejects(compact.decode(Uint8Array.of(1, ...oversized)));

// The installed bridge sees the very same binary record as the browser gateway.
globalThis.window = {BettyApp: {request: async (method, body) => {
  if (method === "save") {
    assert.deepEqual(body, record);
    return {id:"lab"};
  }
  assert.equal(method, "load");
  return record;
}}};
const gateway = runInThisContext(code("gateway") + "\ngateway");
assert.deepEqual(await gateway("save", snapshot), {id:"lab"});
assert.deepEqual(await gateway("load", {id:"lab"}), original);
await assert.rejects(gateway("command", {}));
delete globalThis.window;
console.log("PASS",cases.length,"JS/C vectors, policy,",contract.paths.length,
  "simulated control carriers, exact records and installed bridge");
