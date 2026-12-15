// SPDX-License-Identifier: CERN-OHL-P-2.0
// Inserted into boards[g] in a generated simulation fixture. Expose only
// existing observation points, two byte links and the candidate DAC input.
        wire [21:0] from_group,to_group;
        wire [47:0] selected;
        wire [215:0] pan_l,pan_r;
        wire enable_cfg=unit_box.mixer.select_input[0];
        // Use channel one's profile also for Main. Independent state.
        main_stage stage(clk,rst,tick,unit_box.delay[2],
            unit_box.group.clear,unit_box.group.gateway_window,
            unit_box.tag,unit_box.group.epoch,unit_box.group.active,
            unit_box.group.units,unit_box.group.position,pa_owner,
            unit_box.mixer.phase==230,unit_box.inputs,
            unit_box.mixer.wet_valid,unit_box.mixer.wet,pan_l,pan_r,
            {east,west},from_group,unit_box.group.to_b.accepted,
            unit_box.group.to_a.accepted,to_group,link[g],
            enable_cfg && unit_box.mixer.cfg,enable_cfg && unit_box.mixer.swap,
            address_q[9:0],data_q[32*g+:32],selected,stage_fault[g]);
        for(h=0;h<12;h=h+1)begin: level
            // Vary the two gains by physical unit and local socket.
            assign pan_l[h*18+:18]=512+128*((g*12+h)*13%29);
            assign pan_r[h*18+:18]=384+128*((g*12+h)*17%31);
        end
        assign panel[g]=selected;
        assign sum_event[g]=stage.valid;
        assign pair_event[g]=stage.done;
        assign accepted_sum[g]={stage.clipped,stage.sum_l,stage.sum_r};
        assign pair_result[g]={stage.overload,stage.gain,stage.left,stage.right};
        assign acquired[g]=stage.started;
        assign writing[g]=stage.fresh;
        assign physical[g]=unit_box.dac_out;
        assign active_path[g]=!unit_box.group.clear;
        assign flags[g]={unit_box.usb_errors,unit_box.adc_errors};
        assign stats[g]={unit_box.usb_counts,unit_box.adc_counts};
