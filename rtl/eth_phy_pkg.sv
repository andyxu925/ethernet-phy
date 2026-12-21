package eth_phy_pkg;

  typedef enum logic [7:0] {
    XMII_IDLE  = 8'h07,
    XMII_START = 8'hfb,
    XMII_TERM  = 8'hfd,
    XMII_ERR   = 8'hfe
  } xmii_ctrl_e;

  typedef enum logic [1:0] {
    PCS_SH_DATA = 2'b01,
    PCS_SH_CTRL = 2'b10
  } pcs_sh_e;

  typedef enum logic [7:0] {
    PCS_BLOCK_TYPE_CTRL  = 8'h1e,
    PCS_BLOCK_TYPE_START = 8'h78,
    PCS_BLOCK_TYPE_TERM0 = 8'h87,
    PCS_BLOCK_TYPE_TERM1 = 8'h99,
    PCS_BLOCK_TYPE_TERM2 = 8'haa,
    PCS_BLOCK_TYPE_TERM3 = 8'hb4,
    PCS_BLOCK_TYPE_TERM4 = 8'hcc,
    PCS_BLOCK_TYPE_TERM5 = 8'hd2,
    PCS_BLOCK_TYPE_TERM6 = 8'he1,
    PCS_BLOCK_TYPE_TERM7 = 8'hff
  } pcs_block_type_e;

  typedef enum logic [6:0] {
    PCS_CTRL_IDLE = 7'h00,
    PCS_CTRL_ERR  = 7'h1e
  } pcs_ctrl_code_e;

  typedef struct packed {
    logic [7:0]  ctrl;
    logic [63:0] data;
  } xmii_word_t;

  typedef struct packed {
    logic [63:0] payload;
    pcs_sh_e     sh;
  } pcs_block_t;

endpackage
