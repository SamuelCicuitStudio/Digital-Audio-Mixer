// SPDX-License-Identifier: MIT
"use strict";
// Offline, per-preview-unit only. No credentials, update bytes or device settings
// enter the session, scene serialization, gateway, player or audio engine.
const radioPreview = (() => {
  const views = new WeakMap();
  const venues = [
    ["Venue • FOH", 11, "WPA2", -48],
    ["Studio", 36, "WPA3", -61],
    ["Stage router", 6, "WPA2", -67],
  ];
  const defaults = () => ({
    path: "wireless", mode: "AP", band: "Auto", channel: "6", width: "20", security: "WPA2",
    name: "BETTY " + num(ui.unit), ap: "192.168.4.1", ip: "10.0.0.25",
    gateway: "10.0.0.1", dns: "10.0.0.1", address: "DHCP", retry: "On",
    network: "0", joined: false, scanned: false, tries: 0, errors: 0,
    message: "", source: "Online", idle: false, online: false, report: "",
  });
  function view() {
    const key = box();
    if (!views.has(key)) views.set(key, defaults());
    return views.get(key);
  }
  const modes = { AP:"Standalone", STA:"Join network", APSTA:"Hybrid", Off:"Wired only" };
  const wired = s => s.path==="usb" || s.path==="ethernet";
  const station = s => ["STA","APSTA"].includes(s.mode);
  const ap = s => ["AP","APSTA"].includes(s.mode);
  const freq = ch => ch > 14 ? "5 GHz" : "2.4 GHz";
  const channel = s => s.joined ? venues[s.network][1] :
    ap(s) ? s.heldChannel || Number(s.channel) || (s.band === "5 GHz" ? 36 : 6) : 0;
  const address = s => s.address === "DHCP" ? "10.0.0.25" : s.ip;
  const visible = (t, value) => '<div><dt>' + t + '</dt><dd>' + esc(value) + '</dd></div>';
  const select = (s, key, label, values) =>
    `<label>${label}<select data-radio="${key}">${opts(values.map(v => Array.isArray(v) ? v : [v,v]),s[key])}</select></label>`;
  const field = (s, key, label) =>
    `<label>${label}<input data-radio="${key}" maxlength="32" autocomplete="off" value="${esc(s[key])}"></label>`;
  const button = (act, name, disabled=false) =>
    `<button type="button" data-rf="${act}" ${disabled ? "disabled" : ""}>${name}</button>`;
  function diagnostics(s) {
    const ch = channel(s), v = venues[s.network], enabled = s.mode !== "Off";
    return `<section class="panel radio-stats"><h2>Radio status</h2>
      <div class="rf-readout"><strong>${ch ? freq(ch) : "—"}</strong><span>${ch ? "CH " + ch : "Idle"}</span></div>
      ${s.joined && ap(s) ? '<p>Both interfaces follow the venue. Your hotspot preference is saved.</p>' : ""}
      <dl>${[
        ["Mode",modes[s.mode]],["Hotspot",ap(s) ? s.name : "Off"],["AP address",ap(s) ? s.ap + " /24" : "—"],
        ["Preference",s.band + " · " + (s.channel === "0" ? "Auto" : "CH " + s.channel)],
        ["Width",ch ? (s.joined ? "20 MHz · venue" : s.width === "Auto" ? "20 MHz · auto" : "20 MHz") : "—"],
        ["Station",s.joined ? v[0] : !station(s) ? "Off" : s.tries && s.retry==="On" ? "Retry pending" : "Disconnected"],
        ["External channel",s.joined ? v[1] : "—"],["Station IP",s.joined ? address(s) : "—"],
        ["Signal",s.joined ? v[3]+" dBm" : "—"],["AP clients",ap(s) ? "2 · example" : "0"],
        ["Uptime",ch ? "00:05 · example" : "—"],["Retries / errors",s.tries+" / "+s.errors],
        ["C5 link",enabled ? "Simulated" : "Disabled"],
      ].map(([k,v]) => visible(k,v)).join("")}</dl></section>`;
  }
  function wireless(s) {
    const channels = [0, ...s.band==="5 GHz" ? [] : [1,6,11], ...s.band==="2.4 GHz" ? [] : [36,40]];
    return `<div class="rf-grid"><div class="rf-stack"><section class="panel"><h2>Wireless control</h2>
      ${select(s,"path","Preview session",[
        ...(s.mode==="Off" ? [] : [["wireless","Wi-Fi · tablet or browser"]]),
        ["ethernet","NETWORK · wired admin"],["usb","USB-C · wired admin"]])}
      <label>Operating mode<select data-radio="mode">${Object.entries(modes).map(([k,v])=>
        `<option value="${k}" ${s.mode===k?"selected":""} ${k==="Off"&&!wired(s)?"disabled":""}>${v}</option>`).join("")}</select></label>
      <p>${s.mode==="Off" ? "Wireless service is stopped. Choose Standalone here or use the rear WIFI SETUP button." :
        !wired(s) ? "Wired only requires an administrator connected through NETWORK or USB-C management." :
        "Wired only disconnects every wireless user. The mixer keeps playing."}</p></section>
      <section class="panel"><h2>Rear WIFI SETUP</h2>
        <p>Release after 5 seconds for the protected hotspot. At 15 seconds, reset network settings only. Audio and scenes stay unchanged.</p>
        ${button("recover","Simulate 5 s")}${button("defaults","Simulate 15 s")}</section>
      ${ap(s) ? `<section class="panel"><h2>Hotspot</h2>
      ${field(s,"name","Hotspot SSID")}${select(s,"security","Security",["WPA2","WPA3"])}
      ${select(s,"band","Preferred band",["Auto","2.4 GHz","5 GHz"])}
      ${select(s,"channel","Preferred channel",channels.map(c=>[c,c || "Auto"]))}
      ${select(s,"width","Channel width",[["20","20 MHz"],["Auto","Auto"]])}
      ${field(s,"ap","AP gateway · DHCP /24")}
      <p>Example channels only. The device must apply its regional limits. Secure password entry requires a paired device.</p></section>` : ""}
      </div><div class="rf-stack">
      ${station(s) ? `<section class="panel"><h2>Venue network</h2>
      ${button("scan","Scan examples")}
      ${s.scanned ? `<div class="rf-scan">${venues.map(([ssid,ch,sec,rssi],i)=>
        `<button data-rf="pick" data-id="${i}" ${pressed(String(i)===s.network)}>${esc(ssid)}<small>${freq(ch)} · CH ${ch} · ${sec} · ${rssi} dBm</small></button>`).join("")}</div>` : ""}
      ${select(s,"address","Station IP",["DHCP","Static"])}
      ${s.address==="Static" ? field(s,"ip","IPv4 · /24")+field(s,"gateway","Gateway")+field(s,"dns","DNS") : ""}
      ${select(s,"retry","Auto reconnect",["On","Off"])}
      ${s.joined ? button("loss","Simulate venue loss") : button("connect",s.tries?"Retry preview":"Preview connection",!s.scanned)}
      <p>Examples use a saved profile. No passwords are requested. Changing bands may disconnect clients.</p></section>` : ""}
      <section class="panel"><h2>Maintenance</h2><p>Check online through a connected station or use a local file or USB drive.</p>${button("updates","Open updates")}</section></div>
      ${diagnostics(s)}</div>`;
  }
  function maintenance(s) {
    const available = s.joined && s.online;
    return `<div class="rf-grid"><section class="panel"><h2>Maintenance · Update</h2>
      ${select(s,"source","Release source",["Online","Local file","USB drive"])}
      ${s.source==="Online" ? `<p>${s.joined ? "Station associated. Internet access must be checked separately." : "Use Join network or Hybrid to check online."}</p>
        ${s.joined ? select(s,"online","Internet example",[[false,"Offline"],[true,"Reachable"]]) : button("wireless","Open Wi-Fi")}
        ${select(s,"idle","Check while idle",[[false,"Off"],[true,"When online"]])}
        ${button("check","Check for updates",!available)}` :
        s.source==="Local file" ? `<p>Download the signed file first. Join BETTY’s hotspot and choose the saved file.</p>
        <label>File name only<input type="file" id="release-preview"></label>` :
        `<p>Copy the release to a drive. With local AC power, plug it into USB-C and choose the release in the local console.</p>${button("drive","Preview USB selection")}`}
        <p role="status">${esc(s.report)}</p></section>
      <section class="panel"><h2>Release contents</h2>
      <dl>${["STM32 application","FPGA bitstream","C5 radio"].map(t=>visible(t,"Unknown")).join("")}</dl>
      <p>Check the mixer serial number, installed versions and compatibility before approval. No live device or release catalog is attached.</p></section>
      <section class="panel"><h2>Before installation</h2>
      <p>Use AC. Stop recording and playback, mute the outputs and isolate this mixer from LINK. Verify the entire package, then confirm.</p>
      <p>Reconnect after a radio restart and check the final versions or recovery result.</p>
      ${button("install","Install unavailable",true)}</section></div>`;
  }
  function refresh(s) {
    const node = document.querySelector(".radio-console");
    if (!node) return;
    node.innerHTML = body(s);
  }
  const body = s => `<div class="rf-label">${esc(unitName(ui.unit))} · Offline preview · No hardware changes</div>
    ${s.message ? '<p class="rf-warning" role="status">'+esc(s.message)+'</p>' : ""}
    ${ui.settingsTab==="Wi-Fi" ? wireless(s) : maintenance(s)}`;
  function page() {
    return `<div class="page system-page radio-page">${pageHead("System","Wireless control and maintenance",systemTabs())}
      <div class="radio-console">${body(view())}</div></div>`;
  }
  const valid = x => /^([0-9]{1,3}\.){3}[0-9]{1,3}$/.test(x) &&
    x.split(".").every(v=>+v<=255 && String(+v)===v) && +x.split(".")[0]>0 &&
    +x.split(".")[0]<224 && !x.startsWith("127.") && !/\.(0|255)$/.test(x);
  const net = ip => ip.split(".").slice(0,3).join(".");
  function conflict(s) {
    if (s.address==="Static" && (net(s.ip)!==net(s.gateway) || s.ip===s.gateway))
      return "Use a gateway in the same /24 and a different station address.";
    if (ap(s) && net(s.ap)===net(address(s))) return "Choose a different /24 for the hotspot before joining.";
    return "";
  }
  document.addEventListener("change", e => {
    const el=e.target;
    if (!el.closest(".radio-console")) return;
    const s=view(), k=el.dataset.radio, value=el.value.trim();
    if (el.id==="release-preview") {
      s.report=el.files[0] ? el.files[0].name + " · Name only. File contents remain untouched." : "";
      refresh(s);
      return;
    }
    if (!Object.hasOwn(s,k)) return;
    s.message=s.report="";
    if ((k==="mode" && value==="Off" && !wired(s)) ||
        (k==="path" && s.mode==="Off" && !["usb","ethernet"].includes(value))) {
      s.message="Use an authenticated wired management session.";
      refresh(s);
      return;
    }
    if (k==="name" && (!value || new TextEncoder().encode(value).length>32)) s.message="Use 1 to 32 bytes for the hotspot name.";
    else if (["ap","ip","gateway","dns"].includes(k) && !valid(value)) s.message="Enter a valid IPv4 host address.";
    else {
      const before={...s};
      s[k]=["online","idle"].includes(k) ? value==="true" : value;
      if (["band","channel","mode"].includes(k)) delete s.heldChannel;
      if (k==="band" && value!=="Auto" && value!==freq(+s.channel)) s.channel="0";
      if (k==="mode" && !station(s)) {s.joined=false;s.online=false;s.tries=0;}
      if (["address","gateway","ip","dns"].includes(k)) {s.joined=false;s.online=false;}
      if (s.joined && conflict(s)) {const msg=conflict(s);Object.assign(s,before);s.message=msg;}
    }
    refresh(s);
  });
  document.addEventListener("click",e=>{
    const b=e.target.closest("button[data-rf]");
    if (!b || b.disabled) return;
    const s=view();
    s.message=s.report="";
    switch(b.dataset.rf) {
      case "recover": case "defaults": {
        const reset=b.dataset.rf==="defaults";
        const saved=reset ? defaults() : {...s};
        const path=s.path;
        Object.assign(s,saved,{mode:"AP",path,joined:false,online:false,tries:0});
        delete s.heldChannel;
        s.message=reset ? "Network defaults preview. Rejoin the protected hotspot." :
          "Hotspot restored. Saved network settings retained.";
        break;
      }
      case "updates": case "wireless":
        ui.settingsTab=b.dataset.rf==="updates"?"Update":"Wi-Fi"; render();return;
      case "scan": s.scanned=true;break;
      case "pick": s.network=b.dataset.id;s.joined=false;s.online=false;s.tries=0;break;
      case "connect":
        s.message=conflict(s);
        if (!s.message) {s.joined=true;s.message="Example connection. Clients may need to rejoin the hotspot.";}
        break;
      case "loss":
        if (ap(s)) s.heldChannel=channel(s);
        s.joined=s.online=false;s.errors++;
        if(s.retry==="On") s.tries++;
        s.message=ap(s)?"Venue lost. Hotspot stays available.":"Station disconnected.";
        break;
      case "check": s.report="Preview only. No release server configured. Versions remain unknown.";break;
      case "drive": s.report="Preview only. No drive connected. Inserting one never starts installation.";break;
    }
    refresh(s);
  });
  return {page};
})();
