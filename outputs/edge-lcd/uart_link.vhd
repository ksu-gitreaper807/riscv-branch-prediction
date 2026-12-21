library ieee;
use ieee.std_logic_1164.all;

-- 8N1. RX samples bit centers. TX emits one byte per start pulse.
entity uart_link is
  generic (bit_ticks : positive := 434);
  port (clk, rx : in std_logic; tx : out std_logic;
        rx_valid : out std_logic; rx_byte : out std_logic_vector(7 downto 0);
        tx_start : in std_logic;
        tx_first : in std_logic_vector(7 downto 0);
        tx_busy : out std_logic);
end entity;

architecture rtl of uart_link is
  signal meta, sample : std_logic := '1';
  attribute ASYNC_REG : string;
  attribute ASYNC_REG of meta, sample : signal is "TRUE";
  type rx_state is (idle, start_bit, data_bits, stop_bit);
  signal state : rx_state := idle;
  signal rx_wait, tx_wait : natural range 0 to bit_ticks-1 := 0;
  signal bit_number : natural range 0 to 7 := 0;
  signal received : std_logic_vector(7 downto 0) := (others => '0');
  signal tx_shift : std_logic_vector(9 downto 0) := (others => '1');
  signal remaining : natural range 0 to 10 := 0;
begin
  tx <= tx_shift(0);
  tx_busy <= '1' when remaining /= 0 else '0';
  process(clk)
  begin
    if rising_edge(clk) then
      meta <= rx;
      sample <= meta;
      rx_valid <= '0';
      if state = idle then
        if sample = '0' then
          rx_wait <= bit_ticks/2-1;
          state <= start_bit;
        end if;
      elsif rx_wait > 0 then
        rx_wait <= rx_wait - 1;
      else
        rx_wait <= bit_ticks-1;
        case state is
          when start_bit =>
            if sample = '0' then bit_number <= 0; state <= data_bits;
            else state <= idle; end if;
          when data_bits =>
            received(bit_number) <= sample;
            if bit_number = 7 then state <= stop_bit;
            else bit_number <= bit_number + 1; end if;
          when stop_bit =>
            if sample = '1' then rx_byte <= received; rx_valid <= '1'; end if;
            state <= idle;
          when idle => null;
        end case;
      end if;

      if remaining = 0 then
        if tx_start = '1' then
          tx_shift <= '1' & tx_first & '0';
          remaining <= 10;
          tx_wait <= bit_ticks-1;
        end if;
      elsif tx_wait = 0 then
        tx_shift <= '1' & tx_shift(9 downto 1);
        remaining <= remaining - 1;
        tx_wait <= bit_ticks-1;
      else
        tx_wait <= tx_wait-1;
      end if;
    end if;
  end process;
end architecture;
