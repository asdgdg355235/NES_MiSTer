`timescale 1ns/1ps
module component_gamma_tb;
    reg clk=0, sys=0, ce=0, gamma=0, wr=0;
    reg [9:0] address;
    reg [7:0] value;
    reg [23:0] rgb;
    wire [21:0] gamma_bus;
    assign gamma_bus[20:0]={sys,gamma,wr,address,value};
    always #3 clk=~clk;
    always #5 sys=~sys;
    wire [23:0] ordinary, raw;
    wire pixel;
    video_mixer #(.LINE_LENGTH(260),.GAMMA(1)) mixer (
        .CLK_VIDEO(clk),.ce_pix(ce),.CE_PIXEL(pixel),.scandoubler(1'b0),
        .hq2x(1'b0),.gamma_bus(gamma_bus),.HDMI_FREEZE(1'b0),
        .HSync(1'b0),.VSync(1'b0),.HBlank(1'b0),.VBlank(1'b0),
        .R(rgb[23:16]),.G(rgb[15:8]),.B(rgb[7:0]),.COMPONENT_RGB(raw),
        .VGA_R(ordinary[23:16]),.VGA_G(ordinary[15:8]),.VGA_B(ordinary[7:0])
    );
    integer i;
    reg [23:0] last, expected_raw;
    initial begin
        for (i=0;i<768;i=i+1) begin
            @(negedge sys); wr=1; address=i; value=~i;
        end
        @(negedge sys); wr=0;
        for(i=0;i<1200;i=i+1) begin
            @(negedge clk); ce=1; rgb=$random;
            gamma=i>=400 && i<800;
            repeat(1) @(negedge clk); ce=0;
            repeat(6) @(negedge clk);
            if(i>2 && i!=400 && i!=800) begin
                if(raw!==expected_raw || ordinary!==(gamma ? ~expected_raw : expected_raw))
                    $fatal(1,"mixer i=%d got %h/%h expected %h",i,raw,ordinary,expected_raw);
            end
            expected_raw=last; last=rgb;
        end
        $display("PASS raw and legacy mixer lanes across 1200 pixel enables");
        $finish;
    end
endmodule
