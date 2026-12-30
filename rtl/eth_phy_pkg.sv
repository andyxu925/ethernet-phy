package eth_phy_pkg;

  typedef enum logic [7:0] {
    XMII_TXC_DDDD_DDDD = 8'b0000_0000,
    XMII_TXC_CCCC_CCCC = 8'b1111_1111,
    XMII_TXC_DDDC_CCCC = 8'b0001_1111,
    XMII_TXC_DDDC_DDDC = 8'b0001_0001,
    XMII_TXC_DDDD_DDDC = 8'b0000_0001,
    XMII_TXC_CCCC_DDDC = 8'b1111_0001,
    XMII_TXC_CCCC_CCTD = 8'b1111_1110,
    XMII_TXC_CCCC_CTDD = 8'b1111_1100,
    XMII_TXC_CCCC_TDDD = 8'b1111_1000,
    XMII_TXC_CCCT_DDDD = 8'b1111_0000,
    XMII_TXC_CCTD_DDDD = 8'b1110_0000,
    XMII_TXC_CTDD_DDDD = 8'b1100_0000,
    XMII_TXC_TDDD_DDDD = 8'b1000_0000
  } xmii_txc_e;

  typedef enum logic [7:0] {
    XMII_IDLE  = 8'h07,
    XMII_START = 8'hfb,
    XMII_TERM  = 8'hfd,
    XMII_ERR   = 8'hfe,
    XMII_SEQ   = 8'h9c
  } xmii_ctrl_e;

  typedef enum logic [23:0] {
    XMII_SEQ_LOCAL_FAULT  = {8'h01, 8'h00, 8'h00},
    XMII_SEQ_REMOTE_FAULT = {8'h02, 8'h00, 8'h00}
  } xmii_seq_e;

  typedef enum logic [1:0] {
    PCS_SH_CTRL = 2'b01,
    PCS_SH_DATA = 2'b10
  } pcs_sh_e;

  typedef enum logic [7:0] {
    PCS_BT_C    = 8'h1e,
    PCS_BT_O4   = 8'h2d,
    PCS_BT_S4   = 8'h33,
    PCS_BT_O0S4 = 8'h66,
    PCS_BT_O0O4 = 8'h55,
    PCS_BT_S0   = 8'h78,
    PCS_BT_O0   = 8'h4b,
    PCS_BT_T0   = 8'h87,
    PCS_BT_T1   = 8'h99,
    PCS_BT_T2   = 8'haa,
    PCS_BT_T3   = 8'hb4,
    PCS_BT_T4   = 8'hcc,
    PCS_BT_T5   = 8'hd2,
    PCS_BT_T6   = 8'he1,
    PCS_BT_T7   = 8'hff
  } pcs_bt_e;

  typedef enum logic [6:0] {
    PCS_CTRL_IDLE = 7'h00,
    PCS_CTRL_ERR  = 7'h1e
  } pcs_ctrl_e;

  typedef enum logic [3:0] {PCS_O_CODE_SEQ = 4'h0} pcs_o_code_e;

  typedef struct packed {
    logic [7:0]  ctrl;
    logic [63:0] data;
  } xmii_word_t;

  typedef struct packed {
    logic [63:0] payload;
    pcs_sh_e     sh;
  } pcs_block_t;

endpackage
