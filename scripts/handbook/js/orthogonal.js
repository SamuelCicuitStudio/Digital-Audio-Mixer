// SPDX-License-Identifier: MIT
// Mermaid places the nodes and label rows. Route between adjacent rows so
// each arrow enters a flat face, even at a fan-out or a merge.
(svg) => {
  const doc = new DOMParser().parseFromString(svg, "image/svg+xml");
  const root = doc.documentElement;
  if (root.localName !== "svg") throw new Error("Invalid diagram");
  const nodes = new Map();
  for (const group of root.querySelectorAll(".node")) {
    const match = group.id.match(/^flowchart-([a-zA-Z0-9]+)-\d+$/);
    const box = group.querySelector(":scope > rect.label-container");
    if (!match || !box) throw new Error("Use simple rectangular Mermaid nodes");
    const m = group.transform.baseVal.consolidate().matrix;
    nodes.set(match[1], {
      x: m.e, y: m.f, w: +box.getAttribute("width"), h: +box.getAttribute("height"),
      incoming: [], outgoing: [],
    });
  }
  const links = [...root.querySelectorAll("path.flowchart-link")].map((path) => {
    const [, source, target] = path.id.split("_");
    const from = nodes.get(source), to = nodes.get(target);
    if (!from || !to) throw new Error("Unknown edge " + path.id);
    const edge = { from, to, path };
    from.outgoing.push(edge);
    to.incoming.push(edge);
    return edge;
  });
  if (!links.length) throw new Error("No flowchart arrows");
  for (const node of nodes.values()) {
    node.incoming.sort((a, b) => a.from.x - b.from.x);
    node.outgoing.sort((a, b) => a.to.x - b.to.x);
  }
  function attach(node, edges, edge) {
    const offset = edges.indexOf(edge) - (edges.length - 1) / 2;
    return node.x + offset * Math.min(54, node.w / (edges.length + 1));
  }
  const f = (n) => Math.round(n * 1000) / 1000;
  for (const edge of links) {
    const { path, from, to } = edge;
    const start = path.hasAttribute("marker-start") ? 5 : 0;
    const end = path.hasAttribute("marker-end") ? 5 : 0;
    if (Math.abs(from.y - to.y) < 0.01 && to.x > from.x) {
      path.setAttribute("d", `M${f(from.x+from.w/2+start)},${f(from.y)}H${f(to.x-to.w/2-end)}`);
      continue;
    }
    const y1 = from.y + from.h / 2, y2 = to.y - to.h / 2;
    if (y2 - y1 < 26) throw new Error("Split this route at " + path.id);
    const x1 = f(attach(from, from.outgoing, edge));
    const x2 = f(attach(to, to.incoming, edge));
    const mid = f((y1 + y2) / 2);
    const turn = x1 === x2 ? "" : `V${mid}H${x2}`;
    path.setAttribute("d", `M${x1},${f(y1+start)}${turn}V${f(y2-end)}`);
  }
  // Give each line caption an opaque patch. Mermaid’s translucent default
  // leaves the vertical stroke visible through letters and numbers.
  for (const box of root.querySelectorAll(".edgeLabel rect.background")) {
    if (!box.hasAttribute("width")) continue;
    box.setAttribute("style","fill:#fff;fill-opacity:1;opacity:1;stroke:none");
    box.setAttribute("x", "0");
  }
  return new XMLSerializer().serializeToString(root);
}
