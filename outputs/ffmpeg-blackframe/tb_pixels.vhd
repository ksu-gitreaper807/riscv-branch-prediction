library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use std.env.all;

entity tb_pixels is
    generic (frame_size : positive; frame_total : positive; cutoff : natural := 32);
end;

architecture test of tb_pixels is
    signal clk, reset, valid, last, ready_count : std_logic := '0';
    signal pixel : unsigned(7 downto 0) := (others=>'0');
    signal count : unsigned(31 downto 0);
    signal reports : natural := 0;
begin
    clk <= not clk after 10 ns;
    dut : entity work.dark_pixel_pipe
        port map(clk, reset, valid, last, pixel, to_unsigned(cutoff,8), ready_count, count);
    monitor : process
        file counts : text open write_mode is "counts.txt";
        variable line_out : line;
        variable prev_last, due : boolean := false;
    begin
        wait until rising_edge(clk);
        wait for 1 ns;
        assert (ready_count='1')=due report "Incorrect output latency" severity failure;
        due := prev_last;
        prev_last := valid='1' and last='1';
        if ready_count='1' then
            write(line_out,to_integer(count));
            writeline(counts,line_out);
            reports <= reports+1;
        end if;
    end process;
    feed : process
        type byte_file is file of character;
        file pixels : byte_file open read_mode is "frames.bin";
        variable b : character;
    begin
        reset <= '1'; wait until falling_edge(clk); reset <= '0';
        for frame in 1 to frame_total loop
            for x in 1 to frame_size loop
                if frame=1 and x mod 97=0 then
                    valid <= '0'; last <= '0'; wait until falling_edge(clk);
                end if;
                read(pixels,b);
                pixel <= to_unsigned(character'pos(b),8); valid <= '1';
                if x=frame_size then last <= '1'; else last <= '0'; end if;
                wait until falling_edge(clk);
            end loop;
        end loop;
        assert endfile(pixels) severity failure;
        valid <= '0'; last <= '0';
        for i in 1 to 4 loop wait until falling_edge(clk); end loop;
        assert reports=frame_total severity failure;
        finish;
    end process;
end;
