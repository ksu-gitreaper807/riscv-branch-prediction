library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_lcd is end entity;
architecture test of tb_lcd is
  signal clk, step, reset, automatic, rs, en, ready : std_logic := '0';
  signal rx : std_logic := '1';
  signal data : std_logic_vector(7 downto 0);
  signal running : boolean := true;
begin
  clk <= not clk after 10 ns when running else '0';
  board : entity work.edge_demo generic map (debounce_cycles => 4, auto_cycles => 250000)
    port map (clk, step, reset, '0', automatic, rx, open, ready,
              open, open, open, open, rs, en, data);

  process
    variable last_latch : time := 0 ns;
    procedure read_byte(reg : std_logic; expected : natural; gap : time := 50 us) is
      variable start : time;
    begin
      wait until rising_edge(en) for 65 ms;
      assert en = '1' report "LCD strobe timeout" severity failure;
      start := now;
      assert rs'last_event >= 1 us and data'last_event >= 1 us
        report "LCD setup too short" severity failure;
      wait until falling_edge(en) for 5 us;
      assert en = '0' and now - start >= 1 us report "LCD pulse width" severity failure;
      assert now - last_latch >= gap report "LCD recovery too short" severity failure;
      assert rs = reg and unsigned(data) = expected
        report "Unexpected LCD byte, expected decimal " & integer'image(expected) severity failure;
      assert data'last_event >= now-start and rs'last_event >= now-start severity failure;
      last_latch := now;
      wait for 20 ns;
      assert data'stable(20 ns) and rs'stable(20 ns) report "LCD hold too short" severity failure;
    end procedure;
    procedure row(s : string) is
    begin
      assert s'length = 16 severity failure;
      for i in s'range loop read_byte('1', character'pos(s(i))); end loop;
    end procedure;
    procedure screen(a,b : string) is
    begin
      read_byte('0',16#80#); row(a);
      read_byte('0',16#C0#); row(b);
    end procedure;
    procedure press is
    begin
      step <= '1'; wait for 1 us; step <= '0'; wait for 1 us;
    end procedure;
    procedure send_byte(b : unsigned(7 downto 0)) is
    begin
      rx <= '0'; wait for 8680 ns;
      for i in 0 to 7 loop rx <= b(i); wait for 8680 ns; end loop;
      rx <= '1'; -- caller can observe the LCD while the stop bit arrives
    end procedure;
  begin
    read_byte('0',16#30#, 50 ms); read_byte('0',16#30#, 5 ms);
    read_byte('0',16#30#, 200 us); read_byte('0',16#38#);
    read_byte('0',16#08#); read_byte('0',16#01#);
    read_byte('0',16#06#, 3 ms); read_byte('0',16#0C#);
    screen("BRANCH PREDICTOR","PRESS SW21      ");
    press;
    read_byte('0',16#80#);
    press; -- branch 2 retires before branch 1 has even painted its first row
    row("I03 P:N A:T MISS"); read_byte('0',16#C0#); row("STATE 01>10 M:01");
    screen("I06 P:N A:T MISS","STATE 01>10 M:02");
    press;
    screen("I03 P:T A:N MISS","STATE 10>01 M:03");
    automatic <= '1';
    screen("I06 P:T A:T HIT ","STATE 10>11 M:03");
    automatic <= '0';
    send_byte(x"FE");
    screen("BRANCH PREDICTOR","WAITING FOR UART");
    send_byte(x"7E"); -- slot 63, not taken
    screen("BRANCH PREDICTOR","PRESS SW21      ");
    assert ready = '1' severity failure;
    press;
    screen("I63 P:N A:N HIT ","STATE 01>00 M:00");
    send_byte(x"FF");
    wait until rising_edge(en) for 3 ms;
    assert en = '0' report "Final result should remain visible" severity failure;
    reset <= '1';
    screen("BRANCH PREDICTOR","PRESS SW21      ");
    report "PASS LCD initialization, timing, manual/auto/live branches, coherent rows, end and reset";
    running <= false;
    wait;
  end process;
end architecture;
