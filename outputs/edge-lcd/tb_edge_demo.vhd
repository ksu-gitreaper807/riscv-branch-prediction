library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity tb_edge_demo is end entity;

architecture test of tb_edge_demo is
  signal clk, step_button, reset_button, trace_switch, auto_switch : std_logic := '0';
  signal led : std_logic_vector(5 downto 0);
  signal digit : std_logic_vector(3 downto 0);
  signal seg : std_logic_vector(6 downto 0);
  signal dp : std_logic;
  signal running : boolean := true;
  type samples is array (0 to 23) of natural;
  -- Independent Rocket replay reference: cumulative misses * 64 + LED value.
  constant golden : samples := (86, 150, 205, 219, 278, 283, 333, 347, 406, 411, 461, 475, 534, 539, 589, 693,
                                86, 91, 91, 91, 91, 91, 91, 181);
  type glyphs is array (0 to 9) of std_logic_vector(6 downto 0);
  constant decimal_segments : glyphs := ("1000000","1111001","0100100","0110000","0011001",
                                          "0010010","0000010","1111000","0000000","0010000");
begin
  clk <= not clk after 10 ns when running else '0';
  dut : entity work.edge_demo generic map (debounce_cycles => 4, auto_cycles => 32, scan_bits => 2)
    port map (clk, step_button, reset_button, trace_switch, auto_switch, '1', open, open, led, digit, seg, dp, open, open, open);

  process
    procedure ticks(n : natural) is
    begin
      for i in 1 to n loop wait until falling_edge(clk); end loop;
    end procedure;
    procedure check_sample(value : natural) is
      variable numeral : natural;
    begin
      for i in 1 to 4 loop
        ticks(1);
        assert to_integer(unsigned(led)) = value mod 64 report "LED mismatch" severity failure;
        assert (digit = "0100" or digit = "1000") and dp = '1' severity failure;
        if digit = "0100" then numeral := (value/64)/10;
        else numeral := (value/64) mod 10; end if;
        assert seg = decimal_segments(numeral) report "Miss display mismatch" severity failure;
      end loop;
    end procedure;
    variable first, last : natural;
  begin
    for mode in 0 to 1 loop
      if mode = 0 then trace_switch <= '0'; first := 0; last := 15;
      else trace_switch <= '1'; first := 16; last := 23; end if;
      reset_button <= '1'; ticks(12); reset_button <= '0'; ticks(12);
      check_sample(8); -- weakly not taken, zero misses
      step_button <= '1'; ticks(1); step_button <= '0'; ticks(10);
      check_sample(8); -- a short bounce must not advance the trace
      for i in first to last loop
        step_button <= '1'; ticks(16); step_button <= '0'; ticks(12);
        check_sample(golden(i));
      end loop;
      step_button <= '1'; ticks(16); step_button <= '0'; ticks(12);
      check_sample(golden(last)); -- extra presses after completion
      -- Start a new replay in manual mode, switch to auto, pause partway,
      -- then resume without losing position or history.
      reset_button <= '1'; ticks(12); reset_button <= '0'; ticks(12);
      step_button <= '1'; ticks(12); step_button <= '0'; ticks(12);
      check_sample(golden(first));
      auto_switch <= '1'; ticks(34);
      check_sample(golden(first+1));
      auto_switch <= '0'; ticks(48);
      check_sample(golden(first+1));
      auto_switch <= '1'; ticks(34);
      for i in first+2 to last loop
        check_sample(golden(i));
        ticks(28);
      end loop;
      check_sample(golden(last));
      auto_switch <= '0'; ticks(8);
    end loop;
    report "PASS: manual and auto, pause/resume, both Rocket traces, all 24 predictions and displayed counts" severity note;
    running <= false;
    wait;
  end process;
end architecture;
