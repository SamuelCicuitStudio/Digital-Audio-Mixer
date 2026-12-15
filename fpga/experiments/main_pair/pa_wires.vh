    // No additional external ports. Keep the standalone DAC and FLEX rows.
    wire [21:0] to_group,from_group;
    wire [47:0] selected;
    wire [215:0] pan_l,pan_r;
    wire [15:0] pa_scene,pa_generation;
    wire [31:0] pa_status,pa_epoch;
    wire [2:0] pa_units,pa_position,pa_owner;
    wire [11:0] pa_valid;
    wire [287:0] pa_wet;
    wire pa_start,pa_clear,pa_grant,accept_a,accept_b;
    wire pa_cfg,pa_commit,pa_permit,stage_fault,pa_loaded;
    pa_profile upload(clk,rst,started || tick,wr,addr,data,pa_units,pa_position,
        stage_fault,pa_loaded,pa_cfg,pa_commit,pa_permit,pan_l,pan_r,pa_owner,
        pa_scene,pa_status);
    main_stage stage(clk,rst,tick,delay[2],pa_clear || !pa_permit || flex_fault,
        pa_grant,tag,pa_epoch,pa_generation,pa_units,pa_position,pa_owner,
        pa_start,inputs,pa_valid,pa_wet,pan_l,pan_r,link_in,from_group,
        accept_a,accept_b,to_group,link_out,pa_cfg,pa_commit,addr[9:0],data,
        selected,stage_fault,pa_scene,pa_loaded);
    wire [47:0] physical_pair=join_group ? selected : outputs[335:288];
