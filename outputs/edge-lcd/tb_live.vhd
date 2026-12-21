library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

-- The stimulus file contains decimal request bytes, one per line. Captured
-- bytes come from sampling the actual TX pin, including start and stop bits.
entity tb_live is end entity;
architecture test of tb_live is
  constant bit_time : time := 8680 ns;
  signal clk, step, automatic, reset : std_logic := '0';
  signal rx : std_logic := '1';
  signal tx, ready : std_logic;
  signal led : std_logic_vector(5 downto 0);
  signal running : boolean := true;
  signal n_received : natural := 0;
begin
  clk <= not clk after 10 ns when running else '0';
  board : entity work.edge_demo
    generic map (debounce_cycles => 4, auto_cycles => 12)
    port map (clk, step, reset, '0', automatic, rx, tx, ready, led, open, open, open, open, open, open);
  monitor : process
    file capture : text open write_mode is "reply.txt";
    variable row : line;
    variable b : unsigned(7 downto 0);
  begin
    wait until falling_edge(tx);
    wait for bit_time + bit_time/2;
    for i in 0 to 7 loop b(i) := tx; wait for bit_time; end loop;
    assert tx = '1' report "Invalid stop bit" severity failure;
    write(row, to_integer(b)); writeline(capture,row);
    n_received <= n_received+1;
  end process;
  drive : process
    file requests : text open read_mode is "requests.txt";
    variable row : line;
    variable value, seen, runs : natural := 0;
    variable b : unsigned(7 downto 0);
  begin
    reset <= '1'; wait for 200 ns; reset <= '0'; wait for bit_time;
    while not endfile(requests) loop
      readline(requests,row); read(row,value); b := to_unsigned(value,8);
      seen := n_received;
      rx <= '0'; wait for bit_time;
      for i in 0 to 7 loop rx <= b(i); wait for bit_time; end loop;
      rx <= '1'; wait for bit_time;
      if value = 254 then
        runs := runs+1;
        if runs mod 2 = 1 then automatic <= '0'; else automatic <= '1'; end if;
      end if;
      if value < 128 and automatic = '0' then
        assert ready = '1' and seen = n_received report "Expected a pending branch" severity failure;
        -- A held button from the previous branch must not consume this one.
        wait for 12*bit_time;
        assert ready = '1' and seen+1 = n_received severity failure;
        step <= '0'; wait for bit_time;
        step <= '1'; wait for 20 ns; step <= '0'; wait for bit_time;
        assert ready = '1' report "Bounce advanced predictor" severity failure;
        step <= '1'; -- hold across the next upload
      end if;
      if value < 128 then seen := seen+2; else seen := seen+1; end if;
      wait until n_received = seen for 4*bit_time*10;
      assert n_received = seen report "UART reply timeout" severity failure;
      assert ready = '0' severity failure;
      if value = 255 then assert led(5) = '1' severity failure; end if;
      wait for bit_time;
    end loop;
    report "PASS UART replay" severity note;
    running <= false;
    wait;
  end process;
end architecture;
