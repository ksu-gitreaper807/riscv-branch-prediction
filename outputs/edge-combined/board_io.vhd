library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity board_io is
  port (clk, rx, send : in std_logic;
        tx_byte : in std_logic_vector(7 downto 0);
        picture : in std_logic_vector(255 downto 0);
        tx, busy, received : out std_logic;
        rx_byte : out std_logic_vector(7 downto 0);
        lcd_rs, lcd_e : out std_logic;
        lcd_data : out std_logic_vector(7 downto 0));
end entity;

architecture rtl of board_io is
  signal screen : string(1 to 32);
begin
  chars : for i in 0 to 31 generate
    screen(i+1) <= character'val(to_integer(unsigned(picture(255-i*8 downto 248-i*8))));
  end generate;
  lcd : entity work.lcd_16x2 port map (clk, screen, lcd_rs, lcd_e, lcd_data);
  uart : entity work.uart_link port map
    (clk, rx, tx, received, rx_byte, send, tx_byte, busy);
end architecture;
