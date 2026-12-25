module pcs_rx_descrambler
  import eth_phy_pkg::*;
(
    input  logic       clk_i,
    input  logic       rst_i,
    input  logic       valid_i,
    input  pcs_block_t block_i,
    output logic       valid_o,
    output pcs_block_t block_o
);

  logic [57:0] state_d;
  logic [57:0] state_q;
  logic [63:0] descrambled_payload;

  always_comb begin
    state_d = state_q;
    for (int i = 0; i < 64; i++) begin
      descrambled_payload[i] = block_i.payload[i] ^ state_d[38] ^ state_d[57];
      state_d                = {state_d[56:0], block_i.payload[i]};
    end
  end

  always_ff @(posedge clk_i) begin
    if (rst_i) begin
      valid_o         <= '0;
      state_q         <= '1;
      block_o.payload <= '0;
      block_o.sh      <= PCS_SH_CTRL;
    end else begin
      valid_o <= valid_i;
      if (valid_i) begin
        state_q         <= state_d;
        block_o.payload <= descrambled_payload;
        block_o.sh      <= block_i.sh;
      end
    end
  end

endmodule
