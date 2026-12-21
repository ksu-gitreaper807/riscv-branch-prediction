library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity edge_demo is
  generic (
    debounce_cycles : positive := 500000;  -- 10 ms at 50 MHz
    uart_ticks      : positive := 434; -- 50 MHz / 115200 baud
    auto_cycles     : positive := 25000000; -- two branches/second at 50 MHz
    scan_bits       : positive := 16
  );
  port (
    clk, step_button, reset_button, trace_switch, auto_switch : in std_logic;
    usb_uart_rxd : in std_logic;
    usb_uart_txd : out std_logic;
    ready_led : out std_logic;
    led   : out std_logic_vector(5 downto 0);
    digit : out std_logic_vector(3 downto 0);
    seg   : out std_logic_vector(6 downto 0);
    dp    : out std_logic;
    lcd_rs, lcd_e : out std_logic;
    lcd_data : out std_logic_vector(7 downto 0)
  );
end entity;

architecture rtl of edge_demo is
  -- Each Rocket record stores (PC / 4 mod 64) * 2 + taken.
  type trace_t is array (0 to 23) of natural range 0 to 127;
  constant trace : trace_t := (
    7,13,6,13,7,13,6,13,7,13,6,13,7,13,6,12,
    11,11,11,11,11,11,11,10
  );
  type table_t is array (0 to 63) of unsigned(1 downto 0);
  signal counters : table_t := (others => "01");
  signal meta, sync_inputs : std_logic_vector(3 downto 0) := "0000";
  attribute ASYNC_REG : string;
  attribute ASYNC_REG of meta, sync_inputs : signal is "TRUE";
  signal pressed, optimized : std_logic := '0';
  signal auto_ticks : natural range 0 to auto_cycles-1 := 0;
  signal stable_ticks : natural range 0 to debounce_cycles-1 := 0;
  signal count : natural range 0 to 16 := 0;
  signal misses : natural range 0 to 99 := 0; -- display modulo 100
  signal live, live_done, pending : std_logic := '0';
  signal token, rx_byte, tx_first : std_logic_vector(7 downto 0);
  signal rx_valid, tx_busy, tx_start : std_logic := '0';
  signal result_waiting : std_logic := '0';
  signal result_byte : std_logic_vector(7 downto 0);
  signal sequence_tag : unsigned(2 downto 0) := "000";
  signal finished, prediction, outcome, miss : std_logic := '0';
  signal last_state : unsigned(1 downto 0) := "01";
  signal has_result : std_logic := '0';
  signal last_index : natural range 0 to 63 := 0;
  signal previous_state : unsigned(1 downto 0) := "01";
  signal screen : string(1 to 32);

  function decimal_digit(n : natural) return character is
  begin
    return character'val(character'pos('0') + n);
  end function;

  function bit_char(b : std_logic) return character is
  begin
    if b = '1' then return '1'; else return '0'; end if;
  end function;

  signal scan : unsigned(scan_bits-1 downto 0) := (others => '0');
  signal numeral : natural range 0 to 9;
begin
  display : entity work.lcd_16x2
    port map (clk => clk, screen => screen, rs => lcd_rs, en => lcd_e, data => lcd_data);

  process(has_result, last_index, prediction, outcome, miss, previous_state,
          last_state, misses, live, pending, sync_inputs, finished)
    variable top, bottom : string(1 to 16);
  begin
    if has_result = '1' then
      top := "I00 P:N A:N HIT ";
      top(2) := decimal_digit(last_index / 10);
      top(3) := decimal_digit(last_index mod 10);
      if prediction = '1' then top(7) := 'T'; end if;
      if outcome = '1' then top(11) := 'T'; end if;
      if miss = '1' then top(13 to 16) := "MISS"; end if;
      bottom := "STATE 00>00 M:00";
      bottom(7 to 8) := bit_char(previous_state(1)) & bit_char(previous_state(0));
      bottom(10 to 11) := bit_char(last_state(1)) & bit_char(last_state(0));
      bottom(15) := decimal_digit(misses / 10);
      bottom(16) := decimal_digit(misses mod 10);
    else
      top := "BRANCH PREDICTOR";
      if live = '1' and finished = '1' then bottom := "TRACE EMPTY     ";
      elsif live = '1' and pending = '0' then bottom := "WAITING FOR UART";
      elsif sync_inputs(3) = '1' then bottom := "AUTO REPLAY     ";
      else bottom := "PRESS SW21      "; end if;
    end if;
    screen <= top & bottom;
  end process;

  serial_port : entity work.uart_link generic map (bit_ticks => uart_ticks)
    port map (clk, usb_uart_rxd, usb_uart_txd, rx_valid, rx_byte,
              tx_start, tx_first, tx_busy);

  process(clk)
    variable advance : boolean;
    variable position : natural range 0 to 23;
    variable packed : natural range 0 to 127;
    variable idx : natural range 0 to 63;
    variable trained : unsigned(1 downto 0);
    variable actual : std_logic;
  begin
    if rising_edge(clk) then
      meta <= auto_switch & reset_button & trace_switch & step_button;
      sync_inputs <= meta;
      scan <= scan + 1;
      tx_start <= '0';
      if result_waiting = '1' and tx_busy = '0' and tx_start = '0' then
        tx_first <= result_byte;
        tx_start <= '1';
        result_waiting <= '0';
      end if;
      advance := false;
      if sync_inputs(0) = pressed then
        stable_ticks <= 0;
      elsif stable_ticks = debounce_cycles-1 then
        pressed <= sync_inputs(0);
        advance := sync_inputs(0) = '1';
        stable_ticks <= 0;
      else
        stable_ticks <= stable_ticks + 1;
      end if;

      -- Both modes advance the same state machine on a board-clock edge.
      if sync_inputs(3) = '1' then
        advance := false;
        if sync_inputs(2) = '1' or finished = '1' then
          auto_ticks <= 0;
        elsif auto_ticks = auto_cycles-1 then
          auto_ticks <= 0;
          advance := true;
        else
          auto_ticks <= auto_ticks + 1;
        end if;
      else
        auto_ticks <= 0;
      end if;

      if sync_inputs(2) = '1' or (rx_valid = '1' and rx_byte = x"FE") then
        live <= '0';
        pending <= '0';
        live_done <= '0';
        result_waiting <= '0';
        sequence_tag <= "000";
        if sync_inputs(2) = '0' then
          live <= '1';
          tx_first <= x"FE"; tx_start <= '1';
        end if;
        optimized <= sync_inputs(1);
        has_result <= '0';
        count <= 0;
        misses <= 0;
        prediction <= '0';
        outcome <= '0';
        miss <= '0';
        last_state <= "01";
        counters <= (others => "01");
      elsif live = '1' and rx_valid = '1' then
        if rx_byte = x"FF" and pending = '0' then
          live_done <= '1';
          tx_first <= x"FF"; tx_start <= '1';
        elsif rx_byte(7) = '0' and pending = '0' and live_done = '0' then
          tx_first <= rx_byte; tx_start <= '1'; -- upload acknowledgement
          token <= rx_byte;
          pending <= '1';
        end if;
      elsif advance and finished = '0' and
            (live = '0' or pending = '1') then
        if live = '1' then
          packed := to_integer(unsigned(token(6 downto 0)));
        else
          position := count;
          if optimized = '1' then position := count + 16; end if;
          packed := trace(position);
        end if;
        idx := packed / 2;
        if packed mod 2 = 1 then actual := '1'; else actual := '0'; end if;
        trained := counters(idx);
        has_result <= '1';
        last_index <= idx;
        previous_state <= trained;
        prediction <= trained(1);
        outcome <= actual;
        miss <= trained(1) xor actual;
        if trained(1) /= actual then
          if misses = 99 then misses <= 0; else misses <= misses + 1; end if;
        end if;
        if actual = '1' and trained < 3 then
          trained := trained + 1;
        elsif actual = '0' and trained > 0 then
          trained := trained - 1;
        end if;
        counters(idx) <= trained;
        last_state <= trained;
        if live = '1' then
          result_byte <= '1' & std_logic_vector(sequence_tag) &
                       std_logic_vector(counters(idx)) & std_logic_vector(trained);
          result_waiting <= '1';
          sequence_tag <= sequence_tag + 1;
          pending <= '0';
        else
          count <= count + 1;
        end if;
      end if;
    end if;
  end process;

  finished <= live_done when live = '1' else '1' when (optimized = '0' and count = 16) or
                       (optimized = '1' and count = 8) else '0';
  led <= finished & std_logic_vector(last_state) & miss & outcome & prediction;
  digit <= "0100" when scan(scan'high) = '1' else "1000";
  numeral <= misses / 10 when scan(scan'high) = '1' else misses mod 10;
  dp <= '1';
  ready_led <= pending and live;
  with numeral select seg <=
    "1000000" when 0, "1111001" when 1, "0100100" when 2,
    "0110000" when 3, "0011001" when 4, "0010010" when 5,
    "0000010" when 6, "1111000" when 7, "0000000" when 8,
    "0010000" when 9, "1111111" when others;
end architecture;
