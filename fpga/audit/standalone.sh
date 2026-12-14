#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Keep the standard system assertions. Report all transmitted bytes.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir "$out"
sha256sum simulation/system.f $(cat simulation/system.f) build/vectors/system.{arp,cfg,dac,net} audit/standalone.sh >"$out/sources"
iverilog -V >"$out/iv.version" 2>&1
sed -e '/integer packet_bytes,frames;/a\    integer block_id,packet_log;' \
    -e '/worst=0; frames=0;/a\        if(!$value$plusargs("slot=%d",block_id) || block_id<0 || block_id>=6) fail;\n        packet_log=$fopen("capture.hex","w"); if(!packet_log) fail;' \
    -e '/control(0,(rate<<18)+63);/a\            control(513,block_id<<8);' \
    -e '/if(tv) tx_count=tx_count+1;/a\                    if(dut.join_group!==0 || dut.group.slot_id!==block_id[2:0]) fail;\n                    if(tv) $fwrite(packet_log,"%02x",dout);' \
    -e '/frames=frames+1;/a\                $fwrite(packet_log,"\\n");' \
    -e '/$display("PASS system/i\        $fclose(packet_log);' \
    simulation/system/tb_system.v >"$out/sys.v"
grep '^rtl/' simulation/system.f >"$out/files.f"
iverilog -g2001 -s tb_system -o "$out/test" -f "$out/files.f" "$out/sys.v"
for slot in 0 1 2 3 4 5;do
    mkdir "$out/$slot"
    cp build/vectors/system.{arp,cfg,dac,net} "$out/$slot/"
    (cd "$out/$slot"; vvp ../test +slot="$slot" >run.log
     grep '^PASS system frames=60 ' run.log
     if grep -Eq 'FAIL|ERROR|FATAL' run.log; then exit 1; fi)
done
sha256sum -c --quiet "$out/sources"
