module uart_link_Brtl_434
  (input  clk,
   input  rx,
   output tx,
   output rx_valid,
   output [7:0] rx_byte,
   input  tx_start,
   input  [7:0] tx_first,
   output tx_busy);
  (* ASYNC_REG="TRUE" *) reg meta;
  (* ASYNC_REG="TRUE" *) reg sample;
  reg [1:0] state;
  reg [8:0] rx_wait;
  reg [8:0] tx_wait;
  reg [2:0] bit_number;
  reg [7:0] received;
  reg [9:0] tx_shift;
  reg [3:0] remaining;
  wire n307;
  wire [31:0] n309;
  wire n311;
  wire n312;
  wire n318;
  wire n319;
  wire [1:0] n321;
  wire [8:0] n323;
  wire [31:0] n324;
  wire n326;
  wire [31:0] n327;
  wire [31:0] n329;
  wire [8:0] n330;
  wire n331;
  wire [1:0] n334;
  wire [2:0] n336;
  wire n338;
  wire [31:0] n341;
  wire n343;
  wire [31:0] n344;
  wire [31:0] n346;
  wire [2:0] n347;
  wire [1:0] n349;
  wire [2:0] n350;
  wire n352;
  wire n355;
  wire [7:0] n356;
  wire n358;
  wire n360;
  wire [3:0] n361;
  reg n364;
  reg [7:0] n366;
  reg [1:0] n369;
  reg [2:0] n371;
  reg [7:0] n373;
  wire n375;
  wire [7:0] n376;
  wire [1:0] n377;
  wire [8:0] n379;
  wire [2:0] n380;
  wire [7:0] n381;
  wire n383;
  wire [7:0] n385;
  wire [1:0] n386;
  wire [8:0] n387;
  wire [2:0] n388;
  wire [7:0] n389;
  wire [31:0] n390;
  wire n392;
  wire [8:0] n394;
  wire [9:0] n396;
  wire [8:0] n398;
  wire [9:0] n399;
  wire [3:0] n401;
  wire [31:0] n402;
  wire n404;
  wire [8:0] n405;
  wire [9:0] n407;
  wire [31:0] n408;
  wire [31:0] n410;
  wire [3:0] n411;
  wire [31:0] n412;
  wire [31:0] n414;
  wire [8:0] n415;
  wire [8:0] n417;
  wire [9:0] n418;
  wire [3:0] n419;
  wire [8:0] n420;
  wire [9:0] n421;
  wire [3:0] n422;
  reg n435;
  reg [7:0] n436;
  reg n437;
  reg n438;
  reg [1:0] n439;
  reg [8:0] n440;
  reg [8:0] n441;
  reg [2:0] n442;
  reg [7:0] n443;
  reg [9:0] n444;
  reg [3:0] n445;
  wire n446;
  wire n447;
  wire n448;
  wire n449;
  wire n450;
  wire n451;
  wire n452;
  wire n453;
  wire n454;
  wire n455;
  wire n456;
  wire n457;
  wire n458;
  wire n459;
  wire n460;
  wire n461;
  wire n462;
  wire n463;
  wire n464;
  wire n465;
  wire n466;
  wire n467;
  wire n468;
  wire n469;
  wire n470;
  wire n471;
  wire n472;
  wire n473;
  wire n474;
  wire n475;
  wire n476;
  wire n477;
  wire n478;
  wire n479;
  wire [7:0] n480;
  assign tx = n307; //(module output)
  assign rx_valid = n435; //(module output)
  assign rx_byte = n436; //(module output)
  assign tx_busy = n312; //(module output)
  /*# uart_link.vhd:15:10 */
  always @*
    meta = n437; // (isignal)
  initial
    meta = 1'b1;
  /*# uart_link.vhd:15:16 */
  always @*
    sample = n438; // (isignal)
  initial
    sample = 1'b1;
  /*# uart_link.vhd:19:10 */
  always @*
    state = n439; // (isignal)
  initial
    state = 2'b00;
  /*# uart_link.vhd:20:10 */
  always @*
    rx_wait = n440; // (isignal)
  initial
    rx_wait = 9'b000000000;
  /*# uart_link.vhd:20:19 */
  always @*
    tx_wait = n441; // (isignal)
  initial
    tx_wait = 9'b000000000;
  /*# uart_link.vhd:21:10 */
  always @*
    bit_number = n442; // (isignal)
  initial
    bit_number = 3'b000;
  /*# uart_link.vhd:22:10 */
  always @*
    received = n443; // (isignal)
  initial
    received = 8'b00000000;
  /*# uart_link.vhd:23:10 */
  always @*
    tx_shift = n444; // (isignal)
  initial
    tx_shift = 10'b1111111111;
  /*# uart_link.vhd:24:10 */
  always @*
    remaining = n445; // (isignal)
  initial
    remaining = 4'b0000;
  /*# uart_link.vhd:26:17 */
  assign n307 = tx_shift[0]; // extract
  /*# uart_link.vhd:27:33 */
  assign n309 = {28'b0, remaining};  // uext
  /*# uart_link.vhd:27:33 */
  assign n311 = n309 != 32'b00000000000000000000000000000000;
  /*# uart_link.vhd:27:18 */
  assign n312 = n311 ? 1'b1 : 1'b0;
  /*# uart_link.vhd:34:16 */
  assign n318 = state == 2'b00;
  /*# uart_link.vhd:35:19 */
  assign n319 = ~sample;
  /*# uart_link.vhd:35:9 */
  assign n321 = n319 ? 2'b01 : state;
  /*# uart_link.vhd:35:9 */
  assign n323 = n319 ? 9'b011011000 : rx_wait;
  /*# uart_link.vhd:39:21 */
  assign n324 = {23'b0, rx_wait};  // uext
  /*# uart_link.vhd:39:21 */
  assign n326 = $signed(n324) > $signed(32'b00000000000000000000000000000000);
  /*# uart_link.vhd:40:28 */
  assign n327 = {23'b0, rx_wait};  // uext
  /*# uart_link.vhd:40:28 */
  assign n329 = n327 - 32'b00000000000000000000000000000001;
  /*# uart_link.vhd:40:20 */
  assign n330 = n329[8:0];  // trunc
  /*# uart_link.vhd:45:23 */
  assign n331 = ~sample;
  /*# uart_link.vhd:45:13 */
  assign n334 = n331 ? 2'b10 : 2'b00;
  /*# uart_link.vhd:45:13 */
  assign n336 = n331 ? 3'b000 : bit_number;
  /*# uart_link.vhd:44:11 */
  assign n338 = state == 2'b01;
  /*# uart_link.vhd:49:27 */
  assign n341 = {29'b0, bit_number};  // uext
  /*# uart_link.vhd:49:27 */
  assign n343 = n341 == 32'b00000000000000000000000000000111;
  /*# uart_link.vhd:50:43 */
  assign n344 = {29'b0, bit_number};  // uext
  /*# uart_link.vhd:50:43 */
  assign n346 = n344 + 32'b00000000000000000000000000000001;
  /*# uart_link.vhd:50:32 */
  assign n347 = n346[2:0];  // trunc
  /*# uart_link.vhd:49:13 */
  assign n349 = n343 ? 2'b11 : state;
  /*# uart_link.vhd:49:13 */
  assign n350 = n343 ? bit_number : n347;
  /*# uart_link.vhd:47:11 */
  assign n352 = state == 2'b10;
  /*# uart_link.vhd:52:13 */
  assign n355 = sample ? 1'b1 : 1'b0;
  /*# uart_link.vhd:52:13 */
  assign n356 = sample ? received : n436;
  /*# uart_link.vhd:51:11 */
  assign n358 = state == 2'b11;
  /*# uart_link.vhd:54:11 */
  assign n360 = state == 2'b00;
  /*# uart_link.vhd:43:9 */
  assign n361 = {n360, n358, n352, n338};
  /*# uart_link.vhd:43:9 */
  always @*
    case (n361)
      4'b1000: n364 = 1'b0;
      4'b0100: n364 = n355;
      4'b0010: n364 = 1'b0;
      4'b0001: n364 = 1'b0;
      default: n364 = 1'bX;
    endcase
  /*# uart_link.vhd:43:9 */
  always @*
    case (n361)
      4'b1000: n366 = n436;
      4'b0100: n366 = n356;
      4'b0010: n366 = n436;
      4'b0001: n366 = n436;
      default: n366 = 8'bX;
    endcase
  /*# uart_link.vhd:43:9 */
  always @*
    case (n361)
      4'b1000: n369 = state;
      4'b0100: n369 = 2'b00;
      4'b0010: n369 = n349;
      4'b0001: n369 = n334;
      default: n369 = 2'bX;
    endcase
  /*# uart_link.vhd:43:9 */
  always @*
    case (n361)
      4'b1000: n371 = bit_number;
      4'b0100: n371 = bit_number;
      4'b0010: n371 = n350;
      4'b0001: n371 = n336;
      default: n371 = 3'bX;
    endcase
  /*# uart_link.vhd:43:9 */
  always @*
    case (n361)
      4'b1000: n373 = received;
      4'b0100: n373 = received;
      4'b0010: n373 = n480;
      4'b0001: n373 = received;
      default: n373 = 8'bX;
    endcase
  /*# uart_link.vhd:39:7 */
  assign n375 = n326 ? 1'b0 : n364;
  /*# uart_link.vhd:39:7 */
  assign n376 = n326 ? n436 : n366;
  /*# uart_link.vhd:39:7 */
  assign n377 = n326 ? state : n369;
  /*# uart_link.vhd:39:7 */
  assign n379 = n326 ? n330 : 9'b110110001;
  /*# uart_link.vhd:39:7 */
  assign n380 = n326 ? bit_number : n371;
  /*# uart_link.vhd:39:7 */
  assign n381 = n326 ? received : n373;
  /*# uart_link.vhd:34:7 */
  assign n383 = n318 ? 1'b0 : n375;
  /*# uart_link.vhd:34:7 */
  assign n385 = n318 ? n436 : n376;
  /*# uart_link.vhd:34:7 */
  assign n386 = n318 ? n321 : n377;
  /*# uart_link.vhd:34:7 */
  assign n387 = n318 ? n323 : n379;
  /*# uart_link.vhd:34:7 */
  assign n388 = n318 ? bit_number : n380;
  /*# uart_link.vhd:34:7 */
  assign n389 = n318 ? received : n381;
  /*# uart_link.vhd:58:20 */
  assign n390 = {28'b0, remaining};  // uext
  /*# uart_link.vhd:58:20 */
  assign n392 = n390 == 32'b00000000000000000000000000000000;
  /*# uart_link.vhd:60:27 */
  assign n394 = {1'b1, tx_first};
  /*# uart_link.vhd:60:38 */
  assign n396 = {n394, 1'b0};
  /*# uart_link.vhd:59:9 */
  assign n398 = tx_start ? 9'b110110001 : tx_wait;
  /*# uart_link.vhd:59:9 */
  assign n399 = tx_start ? n396 : tx_shift;
  /*# uart_link.vhd:59:9 */
  assign n401 = tx_start ? 4'b1010 : remaining;
  /*# uart_link.vhd:64:21 */
  assign n402 = {23'b0, tx_wait};  // uext
  /*# uart_link.vhd:64:21 */
  assign n404 = n402 == 32'b00000000000000000000000000000000;
  /*# uart_link.vhd:65:35 */
  assign n405 = tx_shift[9:1]; // extract
  /*# uart_link.vhd:65:25 */
  assign n407 = {1'b1, n405};
  /*# uart_link.vhd:66:32 */
  assign n408 = {28'b0, remaining};  // uext
  /*# uart_link.vhd:66:32 */
  assign n410 = n408 - 32'b00000000000000000000000000000001;
  /*# uart_link.vhd:66:22 */
  assign n411 = n410[3:0];  // trunc
  /*# uart_link.vhd:69:27 */
  assign n412 = {23'b0, tx_wait};  // uext
  /*# uart_link.vhd:69:27 */
  assign n414 = n412 - 32'b00000000000000000000000000000001;
  /*# uart_link.vhd:69:20 */
  assign n415 = n414[8:0];  // trunc
  /*# uart_link.vhd:64:7 */
  assign n417 = n404 ? 9'b110110001 : n415;
  /*# uart_link.vhd:64:7 */
  assign n418 = n404 ? n407 : tx_shift;
  /*# uart_link.vhd:64:7 */
  assign n419 = n404 ? n411 : remaining;
  /*# uart_link.vhd:58:7 */
  assign n420 = n392 ? n398 : n417;
  /*# uart_link.vhd:58:7 */
  assign n421 = n392 ? n399 : n418;
  /*# uart_link.vhd:58:7 */
  assign n422 = n392 ? n401 : n419;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n435 <= n383;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n436 <= n385;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n437 <= rx;
  initial
    n437 = 1'b1;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n438 <= meta;
  initial
    n438 = 1'b1;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n439 <= n386;
  initial
    n439 = 2'b00;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n440 <= n387;
  initial
    n440 = 9'b000000000;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n441 <= n420;
  initial
    n441 = 9'b000000000;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n442 <= n388;
  initial
    n442 = 3'b000;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n443 <= n389;
  initial
    n443 = 8'b00000000;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n444 <= n421;
  initial
    n444 = 10'b1111111111;
  /*# uart_link.vhd:30:5 */
  always @(posedge clk)
    n445 <= n422;
  initial
    n445 = 4'b0000;
  /*# uart_link.vhd:48:13 */
  assign n446 = bit_number[2]; // extract
  /*# uart_link.vhd:48:13 */
  assign n447 = ~n446;
  /*# uart_link.vhd:48:13 */
  assign n448 = bit_number[1]; // extract
  /*# uart_link.vhd:48:13 */
  assign n449 = ~n448;
  /*# uart_link.vhd:48:13 */
  assign n450 = n447 & n449;
  /*# uart_link.vhd:48:13 */
  assign n451 = n447 & n448;
  /*# uart_link.vhd:48:13 */
  assign n452 = n446 & n449;
  /*# uart_link.vhd:48:13 */
  assign n453 = n446 & n448;
  /*# uart_link.vhd:48:13 */
  assign n454 = bit_number[0]; // extract
  /*# uart_link.vhd:48:13 */
  assign n455 = ~n454;
  /*# uart_link.vhd:48:13 */
  assign n456 = n450 & n455;
  /*# uart_link.vhd:48:13 */
  assign n457 = n450 & n454;
  /*# uart_link.vhd:48:13 */
  assign n458 = n451 & n455;
  /*# uart_link.vhd:48:13 */
  assign n459 = n451 & n454;
  /*# uart_link.vhd:48:13 */
  assign n460 = n452 & n455;
  /*# uart_link.vhd:48:13 */
  assign n461 = n452 & n454;
  /*# uart_link.vhd:48:13 */
  assign n462 = n453 & n455;
  /*# uart_link.vhd:48:13 */
  assign n463 = n453 & n454;
  /*# uart_link.vhd:48:13 */
  assign n464 = received[0]; // extract
  /*# uart_link.vhd:48:13 */
  assign n465 = n456 ? sample : n464;
  /*# uart_link.vhd:48:13 */
  assign n466 = received[1]; // extract
  /*# uart_link.vhd:48:13 */
  assign n467 = n457 ? sample : n466;
  /*# uart_link.vhd:48:13 */
  assign n468 = received[2]; // extract
  /*# uart_link.vhd:48:13 */
  assign n469 = n458 ? sample : n468;
  /*# uart_link.vhd:48:13 */
  assign n470 = received[3]; // extract
  /*# uart_link.vhd:48:13 */
  assign n471 = n459 ? sample : n470;
  /*# uart_link.vhd:48:13 */
  assign n472 = received[4]; // extract
  /*# uart_link.vhd:48:13 */
  assign n473 = n460 ? sample : n472;
  /*# uart_link.vhd:48:13 */
  assign n474 = received[5]; // extract
  /*# uart_link.vhd:48:13 */
  assign n475 = n461 ? sample : n474;
  /*# uart_link.vhd:48:13 */
  assign n476 = received[6]; // extract
  /*# uart_link.vhd:48:13 */
  assign n477 = n462 ? sample : n476;
  /*# uart_link.vhd:48:13 */
  assign n478 = received[7]; // extract
  /*# uart_link.vhd:48:13 */
  assign n479 = n463 ? sample : n478;
  /*# uart_link.vhd:48:13 */
  assign n480 = {n479, n477, n475, n473, n471, n469, n467, n465};
endmodule

module lcd_16x2_Brtl
  (input  clk,
   input  [255:0] screen,
   output rs,
   output en,
   output [7:0] data);
  reg [1:0] state;
  reg [5:0] divider;
  reg [15:0] delay_us;
  reg [12:0] recovery_us;
  reg [3:0] init_pos;
  reg [5:0] pos;
  reg [255:0] frame;
  reg rs_q;
  reg en_q;
  reg [7:0] data_q;
  wire [31:0] n95;
  wire n97;
  wire [31:0] n98;
  wire n100;
  wire [31:0] n101;
  wire [31:0] n103;
  wire [15:0] n104;
  wire [31:0] n105;
  wire n107;
  wire [2:0] n108;
  wire n115;
  wire n117;
  wire n119;
  wire [2:0] n120;
  reg [12:0] n125;
  wire [31:0] n126;
  wire [31:0] n128;
  wire [3:0] n129;
  wire [31:0] n130;
  wire n132;
  wire [31:0] n133;
  wire n135;
  wire [31:0] n136;
  wire n138;
  wire [4:0] n139;
  wire [4:0] n141;
  wire [31:0] n146;
  wire [31:0] n148;
  wire [4:0] n149;
  wire [4:0] n151;
  wire [7:0] n156;
  wire [31:0] n157;
  wire n159;
  wire [31:0] n160;
  wire [31:0] n162;
  wire [5:0] n163;
  wire [5:0] n165;
  wire [5:0] n167;
  wire n170;
  wire [7:0] n172;
  wire [5:0] n174;
  wire [255:0] n175;
  wire n177;
  wire [7:0] n179;
  wire [12:0] n181;
  wire [3:0] n183;
  wire [5:0] n184;
  wire [255:0] n185;
  wire n187;
  wire [7:0] n189;
  wire n191;
  wire n193;
  wire [15:0] n194;
  wire [31:0] n195;
  wire n197;
  wire [31:0] n198;
  wire n200;
  wire n201;
  wire [1:0] n204;
  wire n206;
  wire n207;
  wire [1:0] n209;
  wire n211;
  wire [3:0] n212;
  reg [1:0] n216;
  reg [15:0] n218;
  reg [12:0] n220;
  reg [3:0] n222;
  reg [5:0] n224;
  reg [255:0] n226;
  reg n228;
  reg n232;
  reg [7:0] n234;
  wire [1:0] n235;
  wire [15:0] n236;
  wire [12:0] n237;
  wire [3:0] n238;
  wire [5:0] n239;
  wire [255:0] n240;
  wire n241;
  wire n242;
  wire [7:0] n243;
  wire [31:0] n244;
  wire [31:0] n246;
  wire [5:0] n247;
  wire [5:0] n250;
  wire [1:0] n270;
  reg [1:0] n271;
  reg [5:0] n272;
  wire [15:0] n273;
  reg [15:0] n274;
  wire [12:0] n275;
  reg [12:0] n276;
  wire [3:0] n277;
  reg [3:0] n278;
  wire [5:0] n279;
  reg [5:0] n280;
  wire [255:0] n281;
  reg [255:0] n282;
  wire n283;
  reg n284;
  wire n285;
  reg n286;
  wire [7:0] n287;
  reg [7:0] n288;
  wire [7:0] n291; // mem_rd
  wire [7:0] n292;
  wire [7:0] n293;
  assign rs = rs_q; //(module output)
  assign en = en_q; //(module output)
  assign data = data_q; //(module output)
  /*# lcd_16x2.vhd:18:10 */
  always @*
    state = n271; // (isignal)
  initial
    state = 2'b00;
  /*# lcd_16x2.vhd:19:10 */
  always @*
    divider = n272; // (isignal)
  initial
    divider = 6'b000000;
  /*# lcd_16x2.vhd:20:10 */
  always @*
    delay_us = n274; // (isignal)
  initial
    delay_us = 16'b1100001101010000;
  /*# lcd_16x2.vhd:21:10 */
  always @*
    recovery_us = n276; // (isignal)
  initial
    recovery_us = 13'b0000000111100;
  /*# lcd_16x2.vhd:22:10 */
  always @*
    init_pos = n278; // (isignal)
  initial
    init_pos = 4'b0000;
  /*# lcd_16x2.vhd:23:10 */
  always @*
    pos = n280; // (isignal)
  initial
    pos = 6'b000000;
  /*# lcd_16x2.vhd:24:10 */
  always @*
    frame = n282; // (isignal)
  initial
    frame = 256'b0010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000;
  /*# lcd_16x2.vhd:25:10 */
  always @*
    rs_q = n284; // (isignal)
  initial
    rs_q = 1'b0;
  /*# lcd_16x2.vhd:25:16 */
  always @*
    en_q = n286; // (isignal)
  initial
    en_q = 1'b0;
  /*# lcd_16x2.vhd:26:10 */
  always @*
    data_q = n288; // (isignal)
  initial
    data_q = 8'b00000000;
  /*# lcd_16x2.vhd:34:18 */
  assign n95 = {26'b0, divider};  // uext
  /*# lcd_16x2.vhd:34:18 */
  assign n97 = n95 == 32'b00000000000000000000000000110001;
  /*# lcd_16x2.vhd:36:21 */
  assign n98 = {16'b0, delay_us};  // uext
  /*# lcd_16x2.vhd:36:21 */
  assign n100 = $signed(n98) > $signed(32'b00000000000000000000000000000000);
  /*# lcd_16x2.vhd:37:32 */
  assign n101 = {16'b0, delay_us};  // uext
  /*# lcd_16x2.vhd:37:32 */
  assign n103 = n101 - 32'b00000000000000000000000000000001;
  /*# lcd_16x2.vhd:37:23 */
  assign n104 = n103[15:0];  // trunc
  /*# lcd_16x2.vhd:44:27 */
  assign n105 = {28'b0, init_pos};  // uext
  /*# lcd_16x2.vhd:44:27 */
  assign n107 = $signed(n105) < $signed(32'b00000000000000000000000000001000);
  /*# lcd_16x2.vhd:45:32 */
  assign n108 = init_pos[2:0];  // trunc
  /*# lcd_16x2.vhd:47:19 */
  assign n115 = init_pos == 4'b0000;
  /*# lcd_16x2.vhd:48:19 */
  assign n117 = init_pos == 4'b0001;
  /*# lcd_16x2.vhd:49:19 */
  assign n119 = init_pos == 4'b0101;
  /*# lcd_16x2.vhd:46:17 */
  assign n120 = {n119, n117, n115};
  /*# lcd_16x2.vhd:46:17 */
  always @*
    case (n120)
      3'b100: n125 = 13'b0101110111000;
      3'b010: n125 = 13'b0000011001000;
      3'b001: n125 = 13'b1001110001000;
      default: n125 = 13'b0000000111100;
    endcase
  /*# lcd_16x2.vhd:52:38 */
  assign n126 = {28'b0, init_pos};  // uext
  /*# lcd_16x2.vhd:52:38 */
  assign n128 = n126 + 32'b00000000000000000000000000000001;
  /*# lcd_16x2.vhd:52:29 */
  assign n129 = n128[3:0];  // trunc
  /*# lcd_16x2.vhd:53:25 */
  assign n130 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:53:25 */
  assign n132 = n130 == 32'b00000000000000000000000000000000;
  /*# lcd_16x2.vhd:57:25 */
  assign n133 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:57:25 */
  assign n135 = n133 == 32'b00000000000000000000000000010001;
  /*# lcd_16x2.vhd:62:24 */
  assign n136 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:62:24 */
  assign n138 = $signed(n136) <= $signed(32'b00000000000000000000000000010000);
  /*# lcd_16x2.vhd:63:78 */
  assign n139 = pos[4:0];  // trunc
  /*# lcd_16x2.vhd:63:78 */
  assign n141 = 5'b00000 - n139;
  /*# lcd_16x2.vhd:65:81 */
  assign n146 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:65:81 */
  assign n148 = n146 - 32'b00000000000000000000000000000001;
  /*# lcd_16x2.vhd:65:81 */
  assign n149 = n148[4:0];  // trunc
  /*# lcd_16x2.vhd:65:81 */
  assign n151 = 5'b00000 - n149;
  /*# lcd_16x2.vhd:62:17 */
  assign n156 = n138 ? n292 : n293;
  /*# lcd_16x2.vhd:67:24 */
  assign n157 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:67:24 */
  assign n159 = n157 == 32'b00000000000000000000000000100001;
  /*# lcd_16x2.vhd:67:60 */
  assign n160 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:67:60 */
  assign n162 = n160 + 32'b00000000000000000000000000000001;
  /*# lcd_16x2.vhd:67:56 */
  assign n163 = n162[5:0];  // trunc
  /*# lcd_16x2.vhd:67:17 */
  assign n165 = n159 ? 6'b000000 : n163;
  /*# lcd_16x2.vhd:57:15 */
  assign n167 = n135 ? 6'b010010 : n165;
  /*# lcd_16x2.vhd:57:15 */
  assign n170 = n135 ? 1'b0 : 1'b1;
  /*# lcd_16x2.vhd:57:15 */
  assign n172 = n135 ? 8'b11000000 : n156;
  /*# lcd_16x2.vhd:53:15 */
  assign n174 = n132 ? 6'b000001 : n167;
  /*# lcd_16x2.vhd:53:15 */
  assign n175 = n132 ? screen : frame;
  /*# lcd_16x2.vhd:53:15 */
  assign n177 = n132 ? 1'b0 : n170;
  /*# lcd_16x2.vhd:53:15 */
  assign n179 = n132 ? 8'b10000000 : n172;
  /*# lcd_16x2.vhd:44:15 */
  assign n181 = n107 ? n125 : 13'b0000000111100;
  /*# lcd_16x2.vhd:44:15 */
  assign n183 = n107 ? n129 : init_pos;
  /*# lcd_16x2.vhd:44:15 */
  assign n184 = n107 ? pos : n174;
  /*# lcd_16x2.vhd:44:15 */
  assign n185 = n107 ? frame : n175;
  /*# lcd_16x2.vhd:44:15 */
  assign n187 = n107 ? 1'b0 : n177;
  /*# lcd_16x2.vhd:44:15 */
  assign n189 = n107 ? n291 : n179;
  /*# lcd_16x2.vhd:40:13 */
  assign n191 = state == 2'b00;
  /*# lcd_16x2.vhd:69:13 */
  assign n193 = state == 2'b01;
  /*# lcd_16x2.vhd:74:27 */
  assign n194 = {3'b0, recovery_us};  // uext
  /*# lcd_16x2.vhd:75:27 */
  assign n195 = {28'b0, init_pos};  // uext
  /*# lcd_16x2.vhd:75:27 */
  assign n197 = n195 == 32'b00000000000000000000000000001000;
  /*# lcd_16x2.vhd:75:49 */
  assign n198 = {26'b0, pos};  // uext
  /*# lcd_16x2.vhd:75:49 */
  assign n200 = n198 == 32'b00000000000000000000000000000000;
  /*# lcd_16x2.vhd:75:41 */
  assign n201 = n200 & n197;
  /*# lcd_16x2.vhd:75:15 */
  assign n204 = n201 ? 2'b11 : 2'b00;
  /*# lcd_16x2.vhd:72:13 */
  assign n206 = state == 2'b10;
  /*# lcd_16x2.vhd:81:25 */
  assign n207 = screen != frame;
  /*# lcd_16x2.vhd:81:15 */
  assign n209 = n207 ? 2'b00 : state;
  /*# lcd_16x2.vhd:80:13 */
  assign n211 = state == 2'b11;
  /*# lcd_16x2.vhd:39:11 */
  assign n212 = {n211, n206, n193, n191};
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n216 = n209;
      4'b0100: n216 = n204;
      4'b0010: n216 = 2'b10;
      4'b0001: n216 = 2'b01;
      default: n216 = 2'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n218 = delay_us;
      4'b0100: n218 = n194;
      4'b0010: n218 = delay_us;
      4'b0001: n218 = delay_us;
      default: n218 = 16'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n220 = recovery_us;
      4'b0100: n220 = recovery_us;
      4'b0010: n220 = recovery_us;
      4'b0001: n220 = n181;
      default: n220 = 13'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n222 = init_pos;
      4'b0100: n222 = init_pos;
      4'b0010: n222 = init_pos;
      4'b0001: n222 = n183;
      default: n222 = 4'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n224 = pos;
      4'b0100: n224 = pos;
      4'b0010: n224 = pos;
      4'b0001: n224 = n184;
      default: n224 = 6'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n226 = frame;
      4'b0100: n226 = frame;
      4'b0010: n226 = frame;
      4'b0001: n226 = n185;
      default: n226 = 256'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n228 = rs_q;
      4'b0100: n228 = rs_q;
      4'b0010: n228 = rs_q;
      4'b0001: n228 = n187;
      default: n228 = 1'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n232 = en_q;
      4'b0100: n232 = 1'b0;
      4'b0010: n232 = 1'b1;
      4'b0001: n232 = en_q;
      default: n232 = 1'bX;
    endcase
  /*# lcd_16x2.vhd:39:11 */
  always @*
    case (n212)
      4'b1000: n234 = data_q;
      4'b0100: n234 = data_q;
      4'b0010: n234 = data_q;
      4'b0001: n234 = n189;
      default: n234 = 8'bX;
    endcase
  /*# lcd_16x2.vhd:36:9 */
  assign n235 = n100 ? state : n216;
  /*# lcd_16x2.vhd:36:9 */
  assign n236 = n100 ? n104 : n218;
  /*# lcd_16x2.vhd:36:9 */
  assign n237 = n100 ? recovery_us : n220;
  /*# lcd_16x2.vhd:36:9 */
  assign n238 = n100 ? init_pos : n222;
  /*# lcd_16x2.vhd:36:9 */
  assign n239 = n100 ? pos : n224;
  /*# lcd_16x2.vhd:36:9 */
  assign n240 = n100 ? frame : n226;
  /*# lcd_16x2.vhd:36:9 */
  assign n241 = n100 ? rs_q : n228;
  /*# lcd_16x2.vhd:36:9 */
  assign n242 = n100 ? en_q : n232;
  /*# lcd_16x2.vhd:36:9 */
  assign n243 = n100 ? data_q : n234;
  /*# lcd_16x2.vhd:85:28 */
  assign n244 = {26'b0, divider};  // uext
  /*# lcd_16x2.vhd:85:28 */
  assign n246 = n244 + 32'b00000000000000000000000000000001;
  /*# lcd_16x2.vhd:85:20 */
  assign n247 = n246[5:0];  // trunc
  /*# lcd_16x2.vhd:34:7 */
  assign n250 = n97 ? 6'b000000 : n247;
  /*# lcd_16x2.vhd:33:5 */
  assign n270 = n97 ? n235 : state;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n271 <= n270;
  initial
    n271 = 2'b00;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n272 <= n250;
  initial
    n272 = 6'b000000;
  /*# lcd_16x2.vhd:33:5 */
  assign n273 = n97 ? n236 : delay_us;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n274 <= n273;
  initial
    n274 = 16'b1100001101010000;
  /*# lcd_16x2.vhd:33:5 */
  assign n275 = n97 ? n237 : recovery_us;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n276 <= n275;
  initial
    n276 = 13'b0000000111100;
  /*# lcd_16x2.vhd:33:5 */
  assign n277 = n97 ? n238 : init_pos;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n278 <= n277;
  initial
    n278 = 4'b0000;
  /*# lcd_16x2.vhd:33:5 */
  assign n279 = n97 ? n239 : pos;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n280 <= n279;
  initial
    n280 = 6'b000000;
  /*# lcd_16x2.vhd:33:5 */
  assign n281 = n97 ? n240 : frame;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n282 <= n281;
  initial
    n282 = 256'b0010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000;
  /*# lcd_16x2.vhd:33:5 */
  assign n283 = n97 ? n241 : rs_q;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n284 <= n283;
  initial
    n284 = 1'b0;
  /*# lcd_16x2.vhd:33:5 */
  assign n285 = n97 ? n242 : en_q;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n286 <= n285;
  initial
    n286 = 1'b0;
  /*# lcd_16x2.vhd:33:5 */
  assign n287 = n97 ? n243 : data_q;
  /*# lcd_16x2.vhd:33:5 */
  always @(posedge clk)
    n288 <= n287;
  initial
    n288 = 8'b00000000;
  /*# lcd_16x2.vhd:45:32 */
  reg [7:0] n289[7:0] ; // memory
  initial begin
    n289[7] = 8'b00001100;
    n289[6] = 8'b00000110;
    n289[5] = 8'b00000001;
    n289[4] = 8'b00001000;
    n289[3] = 8'b00111000;
    n289[2] = 8'b00110000;
    n289[1] = 8'b00110000;
    n289[0] = 8'b00110000;
    end
  assign n291 = n289[n108];
  /*# lcd_16x2.vhd:45:32 */
  /*# lcd_16x2.vhd:63:78 */
  assign n292 = frame[n141 * 8 +: 8]; //(Bmux)
  /*# lcd_16x2.vhd:65:81 */
  assign n293 = frame[n151 * 8 +: 8]; //(Bmux)
endmodule

module board_io
  (input  clk,
   input  rx,
   input  send,
   input  [7:0] tx_byte,
   input  [255:0] picture,
   output tx,
   output busy,
   output received,
   output [7:0] rx_byte,
   output lcd_rs,
   output lcd_e,
   output [7:0] lcd_data);
  wire [255:0] screen;
  wire [7:0] n7;
  wire [7:0] n9;
  wire [7:0] n11;
  wire [7:0] n13;
  wire [7:0] n15;
  wire [7:0] n17;
  wire [7:0] n19;
  wire [7:0] n21;
  wire [7:0] n23;
  wire [7:0] n25;
  wire [7:0] n27;
  wire [7:0] n29;
  wire [7:0] n31;
  wire [7:0] n33;
  wire [7:0] n35;
  wire [7:0] n37;
  wire [7:0] n39;
  wire [7:0] n41;
  wire [7:0] n43;
  wire [7:0] n45;
  wire [7:0] n47;
  wire [7:0] n49;
  wire [7:0] n51;
  wire [7:0] n53;
  wire [7:0] n55;
  wire [7:0] n57;
  wire [7:0] n59;
  wire [7:0] n61;
  wire [7:0] n63;
  wire [7:0] n65;
  wire [7:0] n67;
  wire [7:0] n69;
  wire \lcd.rs ;
  wire \lcd.en ;
  wire [7:0] \lcd.data ;
  wire \uart.tx ;
  wire \uart.rx_valid ;
  wire [7:0] \uart.rx_byte ;
  wire \uart.tx_busy ;
  wire [255:0] n78;
  assign tx = \uart.tx ; //(module output)
  assign busy = \uart.tx_busy ; //(module output)
  assign received = \uart.rx_valid ; //(module output)
  assign rx_byte = \uart.rx_byte ; //(module output)
  assign lcd_rs = \lcd.rs ; //(module output)
  assign lcd_e = \lcd.en ; //(module output)
  assign lcd_data = \lcd.data ; //(module output)
  /*# board_io.vhd:16:10 */
  assign screen = n78; // (signal)
  /*# board_io.vhd:19:61 */
  assign n7 = picture[255:248]; // extract
  /*# board_io.vhd:19:61 */
  assign n9 = picture[247:240]; // extract
  /*# board_io.vhd:19:61 */
  assign n11 = picture[239:232]; // extract
  /*# board_io.vhd:19:61 */
  assign n13 = picture[231:224]; // extract
  /*# board_io.vhd:19:61 */
  assign n15 = picture[223:216]; // extract
  /*# board_io.vhd:19:61 */
  assign n17 = picture[215:208]; // extract
  /*# board_io.vhd:19:61 */
  assign n19 = picture[207:200]; // extract
  /*# board_io.vhd:19:61 */
  assign n21 = picture[199:192]; // extract
  /*# board_io.vhd:19:61 */
  assign n23 = picture[191:184]; // extract
  /*# board_io.vhd:19:61 */
  assign n25 = picture[183:176]; // extract
  /*# board_io.vhd:19:61 */
  assign n27 = picture[175:168]; // extract
  /*# board_io.vhd:19:61 */
  assign n29 = picture[167:160]; // extract
  /*# board_io.vhd:19:61 */
  assign n31 = picture[159:152]; // extract
  /*# board_io.vhd:19:61 */
  assign n33 = picture[151:144]; // extract
  /*# board_io.vhd:19:61 */
  assign n35 = picture[143:136]; // extract
  /*# board_io.vhd:19:61 */
  assign n37 = picture[135:128]; // extract
  /*# board_io.vhd:19:61 */
  assign n39 = picture[127:120]; // extract
  /*# board_io.vhd:19:61 */
  assign n41 = picture[119:112]; // extract
  /*# board_io.vhd:19:61 */
  assign n43 = picture[111:104]; // extract
  /*# board_io.vhd:19:61 */
  assign n45 = picture[103:96]; // extract
  /*# board_io.vhd:19:61 */
  assign n47 = picture[95:88]; // extract
  /*# board_io.vhd:19:61 */
  assign n49 = picture[87:80]; // extract
  /*# board_io.vhd:19:61 */
  assign n51 = picture[79:72]; // extract
  /*# board_io.vhd:19:61 */
  assign n53 = picture[71:64]; // extract
  /*# board_io.vhd:19:61 */
  assign n55 = picture[63:56]; // extract
  /*# board_io.vhd:19:61 */
  assign n57 = picture[55:48]; // extract
  /*# board_io.vhd:19:61 */
  assign n59 = picture[47:40]; // extract
  /*# board_io.vhd:19:61 */
  assign n61 = picture[39:32]; // extract
  /*# board_io.vhd:19:61 */
  assign n63 = picture[31:24]; // extract
  /*# board_io.vhd:19:61 */
  assign n65 = picture[23:16]; // extract
  /*# board_io.vhd:19:61 */
  assign n67 = picture[15:8]; // extract
  /*# board_io.vhd:19:61 */
  assign n69 = picture[7:0]; // extract
  /*# board_io.vhd:21:3 */
  lcd_16x2_Brtl lcd (
    .clk(clk),
    .screen(screen),
    .rs(\lcd.rs ),
    .en(\lcd.en ),
    .data(\lcd.data ));
  /*# board_io.vhd:22:3 */
  uart_link_Brtl_434 uart (
    .clk(clk),
    .rx(rx),
    .tx_start(send),
    .tx_first(tx_byte),
    .tx(\uart.tx ),
    .rx_valid(\uart.rx_valid ),
    .rx_byte(\uart.rx_byte ),
    .tx_busy(\uart.tx_busy ));
  /*# board_io.vhd:16:10 */
  assign n78 = {n7, n9, n11, n13, n15, n17, n19, n21, n23, n25, n27, n29, n31, n33, n35, n37, n39, n41, n43, n45, n47, n49, n51, n53, n55, n57, n59, n61, n63, n65, n67, n69};
endmodule

