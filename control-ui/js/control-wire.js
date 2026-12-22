// SPDX-License-Identifier: MIT
"use strict";
// Compact profile of protocol/control_v1.proto for the shared console.
// No network access. Only the authenticated adapter may deliver these bytes.
const BettyControlWire = Object.freeze({
  version: 1,
  protocol: "betty.control.v1",
  encode(requestId, expectedRevision, operation, args) {
    const out = new Uint8Array(14);
    let used = 0;
    const put = (value) => {
      if (!Number.isInteger(value) || value < 0 || value > 0xffffffff)
        throw RangeError("Expected a uint32");
      while (value >= 128) {
        out[used++] = (value & 127) | 128;
        value >>>= 7;
      }
      out[used++] = value;
    };
    if (!requestId || !args || typeof args !== "object" || Array.isArray(args))
      throw TypeError("Invalid control request");
    out[used++] = 8;
    put(requestId);
    out[used++] = 16;
    put(expectedRevision);
    if (operation === "mix.mute" && Object.keys(args).length === 2 &&
        Object.hasOwn(args, "slot") && Object.hasOwn(args, "muted") &&
        Number.isInteger(args.slot) && args.slot >= 1 && args.slot <= 12 &&
        typeof args.muted === "boolean") {
      out[used++] = args.muted ? 24 : 32;
      out[used++] = args.slot;
    } else if (operation === "network.wiredOnly" && Object.keys(args).length === 0) {
      out[used++] = 40;
      out[used++] = 1;
    } else {
      throw TypeError("Unsupported operation or arguments");
    }
    return out.subarray(0, used);
  },
  // Only attach after authentication and a fresh snapshot. A single pending
  // edit bounds memory and avoids issuing two writes against one revision.
  attach(socket, revision) {
    if (socket.protocol !== this.protocol || socket.readyState !== 1 ||
        !Number.isInteger(revision) || revision < 0 || revision >= 0xffffffff)
      throw Error("A negotiated connection and current snapshot are required");
    socket.binaryType = "arraybuffer";
    let next = 1, pending, closed = false;
    const stop = () => {
      if (closed) return;
      closed = true;
      socket.removeEventListener("close", stop);
      socket.removeEventListener("error", stop);
      socket.removeEventListener("message", receive);
      if (pending) {
        clearTimeout(pending.timer);
        pending.reject(Error("Outcome unknown. Refresh mixer state."));
        pending = null;
      }
      socket.close();
    };
    const receive = (event) => {
      if (!pending || !(event.data instanceof ArrayBuffer)) return stop();
      try {
        const result = this.decode(new Uint8Array(event.data), pending.id);
        if (result.applied && result.revision !== revision + 1) return stop();
        clearTimeout(pending.timer);
        pending.resolve(result);
        pending = null;
        revision = result.revision;
        if (!result.applied || revision === 0xffffffff || next > 0xffffffff) stop();
      } catch { stop(); }
    };
    socket.addEventListener("close", stop);
    socket.addEventListener("error", stop);
    socket.addEventListener("message", receive);
    return Object.freeze({
      close: stop,
      send: async (operation, args) => {
        if (closed || pending || socket.readyState !== 1) throw Error("Control link unavailable");
        const bytes = this.encode(next, revision, operation, args);
        return new Promise((resolve, reject) => {
          pending = { id: next++, resolve, reject, timer: setTimeout(stop, 5000) };
          try { socket.send(bytes); } catch { stop(); }
        });
      },
    });
  },
  decode(data, pendingId) {
    if (!(data instanceof Uint8Array) || data.length < 6 || data.length > 14)
      throw TypeError("Invalid result size");
    let i = 0;
    const read = (tag) => {
      if (data[i++] !== tag) throw Error("Unexpected result field");
      let result = 0;
      for (let shift = 0; shift <= 28; shift += 7) {
        const b = data[i++];
        if (b === undefined || (shift === 28 && b > 15) || (shift && b === 0))
          throw Error("Invalid result integer");
        result += (b & 127) * (2 ** shift);
        if (b < 128) return result;
      }
      throw Error("Result integer overflow");
    };
    const requestId = read(8), revision = read(16), status = read(24);
    if (i !== data.length || !requestId || requestId !== pendingId || status > 8)
      throw Error("Invalid or stale reply");
    return { requestId, revision, status, applied: status === 0 };
  },
});
