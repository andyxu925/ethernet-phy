module pcs_scrambler_descrambler_loopback
  import eth_phy_pkg::*;
(
    input  logic       clk_i,
    input  logic       tx_rst_i,
    input  logic       rx_rst_i,
    input  logic       valid_i,
    input  pcs_block_t block_i,
    output logic       valid_o,
    output pcs_block_t block_o
);

  logic       scrambler_valid;
  pcs_block_t scrambler_block;

  pcs_tx_scrambler u_pcs_tx_scrambler (
      .clk_i  (clk_i),
      .rst_i  (tx_rst_i),
      .valid_i(valid_i),
      .block_i(block_i),
      .valid_o(scrambler_valid),
      .block_o(scrambler_block)
  );

  pcs_rx_descrambler u_pcs_rx_descrambler (
      .clk_i  (clk_i),
      .rst_i  (rx_rst_i),
      .valid_i(scrambler_valid),
      .block_i(scrambler_block),
      .valid_o(valid_o),
      .block_o(block_o)
  );

endmodule
