`timescale 1ns/1ps
// Exercise the real sys_top routing. The console, PLLs, scaler and YC encoder
// are independent producers here. Their tagged outputs make mux mistakes visible.
module component_routes_tb;
    reg vid=0, sys=0, re=1, vs=0, uio=0, strobe=0;
    reg [15:0] din=0;
    localparam [23:0] source=24'h405080, raw=24'h1040f0;
    wire [17:0] pins;
    sys_top dut(.VGA_R(pins[17:12]),.VGA_G(pins[11:6]),.VGA_B(pins[5:0]));
    always #7 vid=~vid;
    always #5 sys=~sys;
    task word(input [15:0] w);
        begin @(negedge sys); uio=1; strobe=1; din=w; @(posedge sys); #1; end
    endtask
    task finish_cmd;
        begin @(negedge sys); uio=0; strobe=0; @(posedge sys); #1; end
    endtask
    task field;
        begin repeat(20) @(negedge vid); vs=1; repeat(12) @(negedge vid); vs=0; repeat(30) @(negedge vid); end
    endtask
    task check_mode(input eligible);
        begin field(); word('h6e);
            if(dut.gp_in[15:8]!==8'hc3 || dut.gp_in[7:6]!=={2{eligible}} || !dut.gp_in[3])
                $fatal(1,"native mode status %h expected %d",dut.gp_in[15:0],eligible);
            finish_cmd();
        end
    endtask
    function [17:0] six(input [23:0] bytes);
        six={bytes[23:18],bytes[15:10],bytes[7:2]};
    endfunction
    integer fd, cmd, size, response, w, i, rc;
    reg [2047:0] trace;
    reg [17:0] expected;
    initial begin
        force dut.clk_vid=vid; force dut.clk_sys=sys; force dut.clk_hdmi=vid; force dut.hdmi_tx_clk=vid;
        force dut.reset=re; force dut.io_uio=uio; force dut.io_strobe=strobe; force dut.io_din=din;
        force dut.io_dout=0; force dut.io_dout_sys=0;
        force dut.av_dis=0; force dut.vga_fb=0; force dut.vga_scaler=0;
        force dut.VGA_DISABLE=0; force dut.ypbpr_en=1; force dut.yc_en=0;
        force dut.component_native=1; force dut.component_rgb=raw;
        force dut.r_out=source[23:16]; force dut.g_out=source[15:8]; force dut.b_out=source[7:0];
        force dut.de_emu=1; force dut.scanlines=0; force dut.hs_fix=0; force dut.vs_fix=vs;
        force dut.vga_osd.osd_de=0; force dut.ce_pix=1;
        force dut.direct_video=0; force dut.hdmi_data_osd=24'hf51183; force dut.hdmi_de_osd=1;
        repeat(8) @(negedge vid); re=0; field();
        if(!$value$plusargs("trace=%s",trace) || !$value$plusargs("expected=%h",expected)) $fatal;
        fd=$fopen(trace,"r"); if(!fd) $fatal;
        while($fscanf(fd,"%d %d %d",cmd,size,response)==3) begin
            word(cmd);
            for(i=0;i<size;i=i+1) begin rc=$fscanf(fd,"%d",w); if(rc!=1) $fatal; word(w); end
            finish_cmd(); if(cmd=='h71 || cmd=='h72) field();
        end
        $fclose(fd);
        check_mode(1);
        if(pins!==expected || dut.HDMI_TX_D!==24'hf51183 || dut.dv_data_osd!==source)
            $fatal(1,"native/HDMI %h expected %h, HDMI %h direct %h",pins,expected,dut.HDMI_TX_D,dut.dv_data_osd);
        force dut.direct_video=1; repeat(12) @(negedge vid);
        if(dut.HDMI_TX_D!==source || pins!==expected) $fatal(1,"direct HDMI with component active");
        force dut.direct_video=0;
        force dut.vga_osd.osd_pixel=1; force dut.vga_osd.osd_de=7; repeat(9) @(negedge vid);
        if(dut.component_osd!=={3'b111,raw[23:19],3'b110,raw[15:11],3'b110,raw[7:3]} ||
           dut.vga_data_osd!=={3'b111,source[23:19],3'b110,source[15:11],3'b110,source[7:3]}) $fatal(1,"OSD split");
        force dut.vga_osd.osd_de=0;
        force dut.ypbpr_en=0; check_mode(0); if(pins!==six(source)) $fatal(1,"RGB");
        force dut.ypbpr_en=1; force dut.vga_scaler=1; check_mode(0);
        if(pins!==six(dut.vgas_o) || (^pins)===1'bx) $fatal(1,"scaler");
        force dut.vga_scaler=0; force dut.vga_fb=1; check_mode(0);
        if(pins!==six(dut.vgas_o)) $fatal(1,"framebuffer");
        force dut.vga_fb=0; force dut.yc_en=1; force dut.yc_o=24'h5aba7e; check_mode(0);
        if(pins!==six(24'h5aba7e) || dut.dv_data_osd!==24'h5aba7e) $fatal(1,"YC");
        force dut.yc_en=0; force dut.component_native=0; check_mode(0);
        force dut.component_native=1; force dut.av_dis=1; check_mode(0); if(pins!==18'bz) $fatal(1,"analog disabled");
        force dut.av_dis=0; check_mode(1); if(pins!==expected) $fatal(1,"return to component");
        $display("PASS native DAC, OSD, RGB, HDMI, scaled, YC and mode transitions"); $finish;
    end
endmodule
