// Simulation contract for the simple dual-port configuration used by this project.
module altsyncram #(
    parameter operation_mode="", intended_device_family="", ram_block_type="",
    parameter width_a=1, width_b=1, widthad_a=1, widthad_b=1,
    parameter numwords_a=1, numwords_b=1, address_reg_b="", outdata_reg_b="",
    parameter read_during_write_mode_mixed_ports=""
) (
    input clock0, clock1, wren_a, clocken0, clocken1, rden_b, byteena_a,
    input aclr0, aclr1, addressstall_a, addressstall_b,
    input [widthad_a-1:0] address_a, input [widthad_b-1:0] address_b,
    input [width_a-1:0] data_a, output [width_b-1:0] q_b
);
`ifndef YOSYS
    initial begin
        if (operation_mode!="DUAL_PORT" || ram_block_type!="M10K" ||
            width_a!=36 || width_a!=width_b || numwords_a!=numwords_b ||
            address_reg_b!="CLOCK1" || outdata_reg_b!="UNREGISTERED") $fatal;
    end
    reg [width_a-1:0] storage [0:numwords_a-1];
    reg [widthad_b-1:0] address;
    always @(posedge clock0)
        if (clocken0 && wren_a && byteena_a) storage[address_a] <= data_a;
    always @(posedge clock1) if (clocken1 && rden_b) address <= address_b;
    assign q_b = storage[address];
`endif
endmodule
