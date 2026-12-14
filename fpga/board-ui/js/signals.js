// SPDX-License-Identifier: MIT
// Verilog port search, filters and CSV export.
"use strict";
function showPorts(id) {
  $("query").value = "";
  $("direction").value = "";
  $("group").value = id;
  view("ports");
  filter();
  $("group").focus({ preventScroll: true });
}
function fields(p) {
  const banks = p.group.study_banks.map((k) => bankTitle(k)).join(" / ");
  const direct = D.connections[p.name];
  const names = direct.named.length
    ? direct.named.join(", ")
    : "Top logic " + direct.local_cell_types.join(", ");
  return [
    p.name,
    p.direction,
    p.bits,
    p.group.clock,
    p.group.label,
    banks,
    "Unassigned",
    names,
  ];
}
function filter() {
  const q = $("query").value.trim().toLowerCase(),
    g = $("group").value,
    d = $("direction").value;
  list = all.filter(
    (p) =>
      (!g || g === p.group.id) &&
      (!d || p.direction === d) &&
      fields(p).join(" ").toLowerCase().includes(q),
  );
  const bits = (dir) =>
    count(list.filter((p) => p.direction === dir).map((p) => p.bits));
  $("summary").textContent =
    list.length +
    " of " +
    D.ports +
    " ports · " +
    bits("input") +
    " input bits · " +
    bits("output") +
    " output bits";
  $("download").disabled = !list.length;
  $("lines").innerHTML =
    list
      .map(
        (p) =>
          "<tr>" +
          fields(p)
            .map(
              (v, i) =>
                "<td>" +
                (i === 0 || i === 3 || i === 7
                  ? "<code>" + v + "</code>"
                  : i === 6
                    ? '<span class="muted">' + v + "</span>"
                    : v) +
                "</td>",
            )
            .join("") +
          "</tr>",
      )
      .join("") ||
    '<tr><td colspan="8">No ports match. Reset the filters to see the full contract.</td></tr>';
}
$("group").add(new Option("All features", ""));
for (const g of S.groups.filter((g) => g.ports.length))
  $("group").add(new Option(g.label, g.id));
$("clear").onclick = () => showPorts("");
for (const key of ["group", "query", "direction"]) $(key).oninput = filter;
$("download").onclick = () => {
  const lines = [
    [
      "port",
      "direction",
      "bits",
      "domain",
      "feature",
      "study_banks",
      "physical_pin",
      "direct_rtl",
    ],
    ...list.map(fields),
  ];
  const csv =
    lines
      .map((items) =>
        items.map((x) => '"' + String(x).replaceAll('"', '""') + '"').join(","),
      )
      .join("\r\n") + "\r\n";
  const url = URL.createObjectURL(
    new Blob([csv], { type: "text/csv;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "betty-rtl-v" + S.version + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
