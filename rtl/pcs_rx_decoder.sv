module pcs_rx_decoder
  import eth_phy_pkg::*;
(
    input  logic       clk_i,
    input  logic       rst_i,
    input  pcs_block_t rx_coded_i,
    output xmii_word_t rx_raw_o
);

  localparam xmii_word_t EBlockR = '{ctrl: XMII_TXC_CCCC_CCCC, data: {8{XMII_ERR}}};
  localparam xmii_word_t LBlockR = '{
      ctrl: XMII_TXC_DDDC_DDDC,
      data: {2{XMII_SEQ_LOCAL_FAULT, XMII_SEQ}}
  };

  typedef enum logic [2:0] {
    RX_INIT,
    RX_C,
    RX_D,
    RX_T,
    RX_E
  } rx_state_e;

  typedef enum logic [2:0] {
    R_BT_C,
    R_BT_S,
    R_BT_D,
    R_BT_T,
    R_BT_E
  } r_bt_e;

  r_bt_e r_bt_q;
  r_bt_e r_bt_d;

  rx_state_e rx_state_d;
  rx_state_e rx_state_q;

  pcs_block_t rx_coded_q;
  xmii_word_t rx_raw_d;

  function automatic logic is_valid_ctrl(logic [63:0] payload, int offset, int cnt);
    logic valid;

    valid = '1;

    for (int i = 0; i < 8; i++) begin
      if (i < cnt) begin
        if (!(pcs_ctrl_e'(payload[offset+7*i+:7]) inside {PCS_CTRL_IDLE, PCS_CTRL_ERR})) begin
          valid = '0;
        end
      end
    end

    return valid;
  endfunction

  function automatic r_bt_e r_type(pcs_block_t pcs_block);
    r_bt_e r_bt;

    r_bt = R_BT_E;

    case (pcs_block.sh)
      PCS_SH_DATA: begin
        r_bt = R_BT_D;
      end
      PCS_SH_CTRL: begin
        case (pcs_bt_e'(pcs_block.payload[7:0]))
          PCS_BT_C: begin
            if (pcs_block.payload[63:8] == {8{PCS_CTRL_IDLE}}) begin
              r_bt = R_BT_C;
            end
          end
          PCS_BT_O4: begin
            if (pcs_block.payload[39:36] == PCS_O_CODE_SEQ) begin
              if (is_valid_ctrl(pcs_block.payload, 8, 4)) begin
                r_bt = R_BT_C;
              end
            end
          end
          PCS_BT_S4: begin
            if (is_valid_ctrl(pcs_block.payload, 8, 4)) begin
              r_bt = R_BT_S;
            end
          end
          PCS_BT_O0S4: begin
            if (pcs_block.payload[35:32] == PCS_O_CODE_SEQ) begin
              r_bt = R_BT_S;
            end
          end
          PCS_BT_O0O4: begin
            if (pcs_block.payload[39:32] == {2{PCS_O_CODE_SEQ}}) begin
              r_bt = R_BT_C;
            end
          end
          PCS_BT_S0: begin
            r_bt = R_BT_S;
          end
          PCS_BT_O0: begin
            if (pcs_block.payload[35:32] == PCS_O_CODE_SEQ) begin
              if (is_valid_ctrl(pcs_block.payload, 36, 4)) begin
                r_bt = R_BT_C;
              end
            end
          end
          PCS_BT_T0: begin
            if (is_valid_ctrl(pcs_block.payload, 15, 7)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T1: begin
            if (is_valid_ctrl(pcs_block.payload, 22, 6)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T2: begin
            if (is_valid_ctrl(pcs_block.payload, 29, 5)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T3: begin
            if (is_valid_ctrl(pcs_block.payload, 36, 4)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T4: begin
            if (is_valid_ctrl(pcs_block.payload, 43, 3)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T5: begin
            if (is_valid_ctrl(pcs_block.payload, 50, 2)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T6: begin
            if (is_valid_ctrl(pcs_block.payload, 57, 1)) begin
              r_bt = R_BT_T;
            end
          end
          PCS_BT_T7: begin
            r_bt = R_BT_T;
          end
          default: begin
            r_bt = R_BT_E;
          end
        endcase
      end
      default: begin
        r_bt = R_BT_E;
      end
    endcase

    return r_bt;
  endfunction

  function automatic xmii_ctrl_e decode_ctrl(pcs_ctrl_e pcs_ctrl);
    xmii_ctrl_e xmii_ctrl;

    xmii_ctrl = XMII_ERR;

    case (pcs_ctrl)
      PCS_CTRL_IDLE: begin
        xmii_ctrl = XMII_IDLE;
      end
      PCS_CTRL_ERR: begin
        xmii_ctrl = XMII_ERR;
      end
      default: begin
        xmii_ctrl = XMII_ERR;
      end
    endcase

    return xmii_ctrl;
  endfunction

  function automatic xmii_word_t decode(pcs_block_t pcs_block);
    logic [ 7:0]      ctrl;
    logic [ 7:0][7:0] data;
    logic [63:0]      data_flat;

    ctrl = XMII_TXC_CCCC_CCCC;
    data = {>>{{8{XMII_ERR}}}};

    case (pcs_block.sh)
      PCS_SH_DATA: begin
        ctrl = XMII_TXC_DDDD_DDDD;
        data = {>>{pcs_block.payload}};
      end
      PCS_SH_CTRL: begin
        case (pcs_bt_e'(pcs_block.payload[7:0]))
          PCS_BT_C: begin
            ctrl = XMII_TXC_CCCC_CCCC;
            for (int i = 0; i < 8; i++) begin
              data[i] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[8+i*7+:7]));
            end
          end
          PCS_BT_O4: begin
            ctrl = XMII_TXC_DDDC_CCCC;
            for (int i = 0; i < 4; i++) begin
              data[i] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[8+i*7+:7]));
            end
            data[4]   = XMII_SEQ;
            data[7:5] = {>>{pcs_block.payload[63:40]}};
          end
          PCS_BT_S4: begin
            ctrl = XMII_TXC_DDDC_CCCC;
            for (int i = 0; i < 4; i++) begin
              data[i] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[8+i*7+:7]));
            end
            data[4]   = XMII_START;
            data[7:5] = {>>{pcs_block.payload[63:40]}};
          end
          PCS_BT_O0S4: begin
            ctrl = XMII_TXC_DDDC_DDDC;
            data[0] = XMII_SEQ;
            data[3:1] = {>>{pcs_block.payload[31:8]}};
            data[4] = XMII_START;
            data[7:5] = {>>{pcs_block.payload[63:40]}};
          end
          PCS_BT_O0O4: begin
            ctrl = XMII_TXC_DDDC_DDDC;
            data[0] = XMII_SEQ;
            data[3:1] = {>>{pcs_block.payload[31:8]}};
            data[4] = XMII_SEQ;
            data[7:5] = {>>{pcs_block.payload[63:40]}};
          end
          PCS_BT_S0: begin
            ctrl = XMII_TXC_DDDD_DDDC;
            data[0] = XMII_START;
            data[7:1] = {>>{pcs_block.payload[63:8]}};
          end
          PCS_BT_O0: begin
            ctrl = XMII_TXC_CCCC_DDDC;
            data[0] = XMII_SEQ;
            data[3:1] = {>>{pcs_block.payload[31:8]}};
            for (int i = 0; i < 4; i++) begin
              data[i+4] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[36+i*7+:7]));
            end
          end
          PCS_BT_T0: begin
            ctrl = XMII_TXC_CCCC_CCCC;
            data[0] = XMII_TERM;
            for (int i = 0; i < 7; i++) begin
              data[i+1] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[15+i*7+:7]));
            end
          end
          PCS_BT_T1: begin
            ctrl = XMII_TXC_CCCC_CCTD;
            data[0] = pcs_block.payload[15:8];
            data[1] = XMII_TERM;
            for (int i = 0; i < 6; i++) begin
              data[i+2] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[22+i*7+:7]));
            end
          end
          PCS_BT_T2: begin
            ctrl = XMII_TXC_CCCC_CTDD;
            data[1:0] = {>>{pcs_block.payload[23:8]}};
            data[2] = XMII_TERM;
            for (int i = 0; i < 5; i++) begin
              data[i+3] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[29+i*7+:7]));
            end
          end
          PCS_BT_T3: begin
            ctrl = XMII_TXC_CCCC_TDDD;
            data[2:0] = {>>{pcs_block.payload[31:8]}};
            data[3] = XMII_TERM;
            for (int i = 0; i < 4; i++) begin
              data[i+4] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[36+i*7+:7]));
            end
          end
          PCS_BT_T4: begin
            ctrl = XMII_TXC_CCCT_DDDD;
            data[3:0] = {>>{pcs_block.payload[39:8]}};
            data[4] = XMII_TERM;
            for (int i = 0; i < 3; i++) begin
              data[i+5] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[43+i*7+:7]));
            end
          end
          PCS_BT_T5: begin
            ctrl = XMII_TXC_CCTD_DDDD;
            data[4:0] = {>>{pcs_block.payload[47:8]}};
            data[5] = XMII_TERM;
            for (int i = 0; i < 2; i++) begin
              data[i+6] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[50+i*7+:7]));
            end
          end
          PCS_BT_T6: begin
            ctrl = XMII_TXC_CTDD_DDDD;
            data[5:0] = {>>{pcs_block.payload[55:8]}};
            data[6] = XMII_TERM;
            data[7] = decode_ctrl(pcs_ctrl_e'(pcs_block.payload[63:57]));
          end
          PCS_BT_T7: begin
            ctrl = XMII_TXC_TDDD_DDDD;
            data[6:0] = {>>{pcs_block.payload[63:8]}};
            data[7] = XMII_TERM;
          end
          default: begin
            ctrl = XMII_TXC_CCCC_CCCC;
            data = {>>{{8{XMII_ERR}}}};
          end
        endcase
      end
      default: begin
        ctrl = XMII_TXC_CCCC_CCCC;
        data = {>>{{8{XMII_ERR}}}};
      end
    endcase

    data_flat = {>>{data}};
    return '{ctrl: ctrl, data: data_flat};
  endfunction

  assign r_bt_d = r_type(rx_coded_i);

  always_comb begin
    case (rx_state_q)
      RX_INIT: begin
        case (r_bt_q)
          R_BT_C: begin
            rx_state_d = RX_C;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_S: begin
            rx_state_d = RX_D;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_D, R_BT_T, R_BT_E: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
          default: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
        endcase
      end
      RX_C: begin
        case (r_bt_q)
          R_BT_C: begin
            rx_state_d = RX_C;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_S: begin
            rx_state_d = RX_D;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_D, R_BT_T, R_BT_E: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
          default: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
        endcase
      end
      RX_D: begin
        case (r_bt_q)
          R_BT_D: begin
            rx_state_d = RX_D;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_T: begin
            case (r_bt_d)
              R_BT_C, R_BT_S: begin
                rx_state_d = RX_T;
                rx_raw_d   = decode(rx_coded_q);
              end
              R_BT_D, R_BT_T, R_BT_E: begin
                rx_state_d = RX_E;
                rx_raw_d   = EBlockR;
              end
              default: begin
                rx_state_d = RX_E;
                rx_raw_d   = EBlockR;
              end
            endcase
          end
          R_BT_C, R_BT_S, R_BT_E: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
          default: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
        endcase
      end
      RX_T: begin
        case (r_bt_q)
          R_BT_C: begin
            rx_state_d = RX_C;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_S: begin
            rx_state_d = RX_D;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_D, R_BT_T, R_BT_E: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
          default: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
        endcase
      end
      RX_E: begin
        case (r_bt_q)
          R_BT_C: begin
            rx_state_d = RX_C;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_D: begin
            rx_state_d = RX_D;
            rx_raw_d   = decode(rx_coded_q);
          end
          R_BT_T: begin
            case (r_bt_d)
              R_BT_C, R_BT_S: begin
                rx_state_d = RX_T;
                rx_raw_d   = decode(rx_coded_q);
              end
              R_BT_D, R_BT_T, R_BT_E: begin
                rx_state_d = RX_E;
                rx_raw_d   = EBlockR;
              end
              default: begin
                rx_state_d = RX_E;
                rx_raw_d   = EBlockR;
              end
            endcase
          end
          R_BT_S, R_BT_E: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
          default: begin
            rx_state_d = RX_E;
            rx_raw_d   = EBlockR;
          end
        endcase
      end
      default: begin
        rx_state_d = RX_E;
        rx_raw_d   = EBlockR;
      end
    endcase
  end

  always_ff @(posedge clk_i) begin
    if (rst_i) begin
      r_bt_q     <= R_BT_C;
      rx_state_q <= RX_INIT;
      rx_coded_q <= {{8{PCS_CTRL_IDLE}}, PCS_BT_C, PCS_SH_CTRL};
      rx_raw_o   <= LBlockR;
    end else begin
      r_bt_q     <= r_bt_d;
      rx_state_q <= rx_state_d;
      rx_coded_q <= rx_coded_i;
      rx_raw_o   <= rx_raw_d;
    end
  end

endmodule
