library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- EDGE J7, HD44780-compatible 8-bit write-only interface, 50 MHz input.
entity lcd_16x2 is
  port (clk : in std_logic;
        screen : in string(1 to 32);
        rs, en : out std_logic;
        data : out std_logic_vector(7 downto 0));
end entity;

architecture rtl of lcd_16x2 is
  type init_bytes is array (0 to 7) of std_logic_vector(7 downto 0);
  constant init : init_bytes := (x"30", x"30", x"30", x"38",
                                 x"08", x"01", x"06", x"0C");
  type state_t is (next_byte, setup, pulse, idle);
  signal state : state_t := next_byte;
  signal divider : natural range 0 to 49 := 0;
  signal delay_us : natural range 0 to 50000 := 50000;
  signal recovery_us : natural range 0 to 5000 := 60;
  signal init_pos : natural range 0 to init'length := 0;
  signal pos : natural range 0 to 33 := 0;
  signal frame : string(1 to 32) := (others => ' ');
  signal rs_q, en_q : std_logic := '0';
  signal data_q : std_logic_vector(7 downto 0) := (others => '0');
begin
  rs <= rs_q;
  en <= en_q;
  data <= data_q;
  process(clk)
  begin
    if rising_edge(clk) then
      if divider = 49 then
        divider <= 0;
        if delay_us > 0 then
          delay_us <= delay_us - 1;
        else
          case state is
            when next_byte =>
              state <= setup;
              rs_q <= '0';
              recovery_us <= 60;
              if init_pos < init'length then
                data_q <= init(init_pos);
                case init_pos is
                  when 0 => recovery_us <= 5000;
                  when 1 => recovery_us <= 200;
                  when 5 => recovery_us <= 3000; -- clear display
                  when others => null;
                end case;
                init_pos <= init_pos + 1;
              elsif pos = 0 then
                frame <= screen; -- both rows describe the same retired branch
                data_q <= x"80";
                pos <= 1;
              elsif pos = 17 then
                data_q <= x"C0";
                pos <= 18;
              else
                rs_q <= '1';
                if pos <= 16 then
                  data_q <= std_logic_vector(to_unsigned(character'pos(frame(pos)), 8));
                else
                  data_q <= std_logic_vector(to_unsigned(character'pos(frame(pos-1)), 8));
                end if;
                if pos = 33 then pos <= 0; else pos <= pos + 1; end if;
              end if;
            when setup =>
              en_q <= '1';
              state <= pulse;
            when pulse =>
              en_q <= '0';
              delay_us <= recovery_us;
              if init_pos = init'length and pos = 0 then
                state <= idle;
              else
                state <= next_byte;
              end if;
            when idle =>
              if screen /= frame then state <= next_byte; end if;
          end case;
        end if;
      else
        divider <= divider + 1;
      end if;
    end if;
  end process;
end architecture;
