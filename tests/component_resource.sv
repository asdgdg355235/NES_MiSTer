// Independent system write and native video read clocks.
module component_resource(
    input clk, wr_clk, reset, selected, strobe, eligible, vs, hs, cs, de,
    input [15:0] din, input [23:0] rgb, raw_rgb,
    output [15:0] reply, output [23:0] pins, output [3:0] sync
);
    wire enabled, wr, selected_out;
    wire [4:0] r,g,b;
    wire [35:0] value;
    component_upload u(wr_clk,clk,reset,selected,strobe,din,vs,eligible,reply,enabled,wr,r,g,b,value,selected_out);
    component_video #(.SEPARATE_RGB(1)) v(clk,wr_clk,wr,enabled,eligible,r,g,b,value,hs,vs,cs,de,rgb,pins,
                      sync[3],sync[2],sync[1],sync[0],raw_rgb,reset,selected_out);
endmodule
