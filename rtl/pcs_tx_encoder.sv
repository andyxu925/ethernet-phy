module pcs_tx_encoder
  import eth_phy_pkg::*;
(
    input  logic       clk_i,
    input  logic       rst_i,
    input  xmii_word_t tx_raw_i,
    output pcs_block_t tx_coded_o
);

  localparam pcs_block_t EBlockT = '{payload: {{8{PCS_CTRL_ERR}}, PCS_BT_C}, sh: PCS_SH_CTRL};
  localparam pcs_block_t LBlockT = '{
      payload: {XMII_SEQ_LOCAL_FAULT, {2{PCS_O_CODE_SEQ}}, XMII_SEQ_LOCAL_FAULT, PCS_BT_O0O4},
      sh: PCS_SH_CTRL
  };

  typedef enum logic [2:0] {
    TX_INIT,
    TX_C,
    TX_D,
    TX_T,
    TX_E
  } tx_state_e;

  typedef enum logic [2:0] {
    T_BT_C,
    T_BT_S,
    T_BT_D,
    T_BT_T,
    T_BT_E
  } t_bt_e;

  pcs_block_t block;
  t_bt_e      bt;

  tx_state_e  tx_state_d;
  tx_state_e  tx_state_q;
  pcs_block_t tx_coded_d;

  function automatic pcs_block_t encode(input xmii_word_t xmii_word);
    logic       [7:0][7:0] data;
    logic       [7:0][6:0] ctrl;
    pcs_block_t            pcs_block;

    data = {>>{xmii_word.data}};
    for (int i = 0; i < 8; i++) begin
      case (xmii_ctrl_e'(data[i]))
        XMII_IDLE: begin
          ctrl[i] = PCS_CTRL_IDLE;
        end
        XMII_START, XMII_TERM, XMII_ERR, XMII_SEQ: begin
          ctrl[i] = PCS_CTRL_ERR;
        end
        default: begin
          ctrl[i] = PCS_CTRL_ERR;
        end
      endcase
    end
    pcs_block = EBlockT;

    case (xmii_txc_e'(xmii_word.ctrl))
      XMII_TXC_DDDD_DDDD: begin
        pcs_block.payload = {>>{data}};
        pcs_block.sh      = PCS_SH_DATA;
      end
      XMII_TXC_CCCC_CCCC: begin
        if (data[0] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:1], 7'b0000000, PCS_BT_T0}};
          pcs_block.sh      = PCS_SH_CTRL;
        end else begin
          pcs_block.payload = {>>{ctrl, PCS_BT_C}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_DDDC_CCCC: begin
        if (data[4] == XMII_START) begin
          pcs_block.payload = {>>{data[7:5], 4'b0000, ctrl[3:0], PCS_BT_S4}};
          pcs_block.sh      = PCS_SH_CTRL;
        end else if (data[4] == XMII_SEQ) begin
          pcs_block.payload = {>>{data[7:5], PCS_O_CODE_SEQ, ctrl[3:0], PCS_BT_O4}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_DDDC_DDDC: begin
        if (data[0] == XMII_SEQ && data[4] == XMII_START) begin
          pcs_block.payload = {>>{data[7:5], 4'b0000, PCS_O_CODE_SEQ, data[3:1], PCS_BT_O0S4}};
          pcs_block.sh      = PCS_SH_CTRL;
        end else if (data[0] == XMII_SEQ && data[4] == XMII_SEQ) begin
          pcs_block.payload = {>>{data[7:5], {2{PCS_O_CODE_SEQ}}, data[3:1], PCS_BT_O0O4}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_DDDD_DDDC: begin
        if (data[0] == XMII_START) begin
          pcs_block.payload = {>>{data[7:1], PCS_BT_S0}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCCC_DDDC: begin
        if (data[0] == XMII_SEQ) begin
          pcs_block.payload = {>>{ctrl[7:4], PCS_O_CODE_SEQ, data[3:1], PCS_BT_O0}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCCC_CCTD: begin
        if (data[1] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:2], 6'b000000, data[0], PCS_BT_T1}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCCC_CTDD: begin
        if (data[2] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:3], 5'b00000, data[1:0], PCS_BT_T2}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCCC_TDDD: begin
        if (data[3] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:4], 4'b0000, data[2:0], PCS_BT_T3}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCCT_DDDD: begin
        if (data[4] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:5], 3'b000, data[3:0], PCS_BT_T4}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CCTD_DDDD: begin
        if (data[5] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7:6], 2'b00, data[4:0], PCS_BT_T5}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_CTDD_DDDD: begin
        if (data[6] == XMII_TERM) begin
          pcs_block.payload = {>>{ctrl[7], 1'b0, data[5:0], PCS_BT_T6}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      XMII_TXC_TDDD_DDDD: begin
        if (data[7] == XMII_TERM) begin
          pcs_block.payload = {>>{data[6:0], PCS_BT_T7}};
          pcs_block.sh      = PCS_SH_CTRL;
        end
      end
      default: begin
        pcs_block = EBlockT;
      end
    endcase

    return pcs_block;
  endfunction

  function automatic t_bt_e t_type(input pcs_block_t pcs_block);
    t_bt_e t_bt;

    t_bt = T_BT_E;

    case (pcs_block.sh)
      PCS_SH_DATA: begin
        t_bt = T_BT_D;
      end
      PCS_SH_CTRL: begin
        case (pcs_bt_e'(pcs_block.payload[7:0]))
          PCS_BT_C: begin
            if (pcs_block.payload[63:8] == {8{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_C;
            end
          end
          PCS_BT_O4: begin
            if (pcs_block.payload[35:8] == {4{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_C;
            end
          end
          PCS_BT_S4: begin
            if (pcs_block.payload[35:8] == {4{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_S;
            end
          end
          PCS_BT_O0S4: begin
            t_bt = T_BT_S;
          end
          PCS_BT_O0O4: begin
            t_bt = T_BT_C;
          end
          PCS_BT_S0: begin
            t_bt = T_BT_S;
          end
          PCS_BT_O0: begin
            if (pcs_block.payload[63:36] == {4{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_C;
            end
          end
          PCS_BT_T0: begin
            if (pcs_block.payload[63:15] == {7{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T1: begin
            if (pcs_block.payload[63:22] == {6{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T2: begin
            if (pcs_block.payload[63:29] == {5{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T3: begin
            if (pcs_block.payload[63:36] == {4{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T4: begin
            if (pcs_block.payload[63:43] == {3{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T5: begin
            if (pcs_block.payload[63:50] == {2{PCS_CTRL_IDLE}}) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T6: begin
            if (pcs_block.payload[63:57] == PCS_CTRL_IDLE) begin
              t_bt = T_BT_T;
            end
          end
          PCS_BT_T7: begin
            t_bt = T_BT_T;
          end
          default: begin
            t_bt = T_BT_E;
          end
        endcase
      end
      default: begin
        t_bt = T_BT_E;
      end
    endcase

    return t_bt;
  endfunction

  assign block = encode(tx_raw_i);
  assign bt    = t_type(block);

  always_comb begin
    case (tx_state_q)
      TX_INIT: begin
        case (bt)
          T_BT_C: begin
            tx_state_d = TX_C;
            tx_coded_d = block;
          end
          T_BT_S: begin
            tx_state_d = TX_D;
            tx_coded_d = block;
          end
          T_BT_D, T_BT_T, T_BT_E: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
          default: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
        endcase
      end

      TX_C: begin
        case (bt)
          T_BT_C: begin
            tx_state_d = TX_C;
            tx_coded_d = block;
          end
          T_BT_S: begin
            tx_state_d = TX_D;
            tx_coded_d = block;
          end
          T_BT_D, T_BT_T, T_BT_E: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
          default: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
        endcase
      end

      TX_D: begin
        case (bt)
          T_BT_D: begin
            tx_state_d = TX_D;
            tx_coded_d = block;
          end
          T_BT_T: begin
            tx_state_d = TX_T;
            tx_coded_d = block;
          end
          T_BT_C, T_BT_S, T_BT_E: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
          default: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
        endcase
      end

      TX_T: begin
        case (bt)
          T_BT_C: begin
            tx_state_d = TX_C;
            tx_coded_d = block;
          end
          T_BT_S: begin
            tx_state_d = TX_D;
            tx_coded_d = block;
          end
          T_BT_D, T_BT_T, T_BT_E: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
          default: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
        endcase
      end

      TX_E: begin
        case (bt)
          T_BT_C: begin
            tx_state_d = TX_C;
            tx_coded_d = block;
          end
          T_BT_D: begin
            tx_state_d = TX_D;
            tx_coded_d = block;
          end
          T_BT_T: begin
            tx_state_d = TX_T;
            tx_coded_d = block;
          end
          T_BT_S, T_BT_E: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
          default: begin
            tx_state_d = TX_E;
            tx_coded_d = EBlockT;
          end
        endcase
      end

      default: begin
        tx_state_d = TX_E;
        tx_coded_d = EBlockT;
      end
    endcase
  end

  always_ff @(posedge clk_i) begin
    if (rst_i) begin
      tx_state_q <= TX_INIT;
      tx_coded_o <= LBlockT;
    end else begin
      tx_state_q <= tx_state_d;
      tx_coded_o <= tx_coded_d;
    end
  end

endmodule
