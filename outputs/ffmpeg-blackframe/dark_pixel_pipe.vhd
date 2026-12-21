library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Stream visible luma bytes in row order. Omit line padding.
-- frame_last is high on the last valid pixel of a frame.
entity dark_pixel_pipe is
    port (clk, reset, valid, frame_last : in std_logic;
          pixel, threshold : in unsigned(7 downto 0);
          count_valid : out std_logic;
          frame_count : out unsigned(31 downto 0));
end;

architecture rtl of dark_pixel_pipe is
    signal pixel_q, threshold_q : unsigned(7 downto 0);
    signal valid_q, last_q, cmp_valid, cmp_last, dark : std_logic;
    signal total : unsigned(31 downto 0);
begin
    process(clk)
        variable updated : unsigned(31 downto 0);
    begin
        if rising_edge(clk) then
            if reset='1' then
                valid_q <= '0';
                cmp_valid <= '0';
                total <= (others=>'0');
                count_valid <= '0';
                frame_count <= (others=>'0');
            else
                -- Stage 1: latch a pixel and its control signals.
                valid_q <= valid;
                last_q <= frame_last;
                pixel_q <= pixel;
                threshold_q <= threshold;

                -- Stage 2: classify the previous stage's pixel.
                cmp_valid <= valid_q;
                cmp_last <= last_q;
                if valid_q='1' then
                    if pixel_q < threshold_q then dark <= '1'; else dark <= '0'; end if;
                end if;

                -- Stage 3: count it. Include the final pixel before reporting.
                count_valid <= '0';
                if cmp_valid='1' then
                    updated := total;
                    if dark='1' then updated := total + 1; end if;
                    if cmp_last='1' then
                        frame_count <= updated;
                        count_valid <= '1';
                        total <= (others=>'0');
                    else
                        total <= updated;
                    end if;
                end if;
            end if;
        end if;
    end process;
end;
