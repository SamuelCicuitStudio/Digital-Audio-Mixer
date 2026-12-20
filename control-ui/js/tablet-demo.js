// SPDX-License-Identifier: MIT
"use strict";
// Explicit offline walkthrough. No native access, network or hardware credentials.
if (!window.BettyApp && location.protocol === "file:" &&
    new URLSearchParams(location.search).get("demo") === "tablet") {
  let selected;
  window.BettyApp = {
    simulated: true,
    async request(method, body) {
      if (method==="find") return {version:1,mixers:[
        {id:"BTY-0073",name:"Stage left",path:"Hotspot"},
        {id:"BTY-0073",name:"Stage left",path:"NETWORK"},
        {id:"BTY-0216",name:"Monitor desk",path:"Wi-Fi"},
      ]};
      if (method === "connect" && ["BTY-0073", "BTY-0216"].includes(body.id)) {
        selected = body.id;
      } else if (method !== "discover" || !selected) {
        throw Error("No device in the preview");
      }
      return {version:1, boards:[{
        id:selected, name:selected === "BTY-0073" ? "Stage left" : "Monitor desk",
        model:"BTY-12", firmware:"Preview", flex:12, eqBands:8, rates:[48,96],
        usb:true, network:true, simulated:true
      }]};
    }
  };
}
