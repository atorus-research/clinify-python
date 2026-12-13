on run argv
  set outPath to item 1 of argv
  tell application "Microsoft Word"
    set d to make new document
    set n to 12
    set t to make new table at d with properties {number of rows:n, number of columns:2}
    repeat with i from 1 to n
      repeat with c from 1 to 2
        set content of text object of cell c of row i of t to ("Row" & i & "c" & c)
      end repeat
    end repeat
    set r to text object of d
    set name of font object of r to "Courier New"
    set font size of font object of r to 9
    set space before of paragraph format of r to 0
    set space after of paragraph format of r to 0
    set line spacing rule of paragraph format of r to line space single
    repeat with c from 1 to 2
      set top padding of cell c of row 3 of t to 9
      set space before of paragraph format of text object of cell c of row 5 of t to 9
      set space before auto of paragraph format of text object of cell c of row 7 of t to true
      set top padding of cell c of row 9 of t to 9
      set space before of paragraph format of text object of cell c of row 9 of t to 9
    end repeat
    save as d file name outPath
    set nm to name of d
    close d saving no
    return nm
  end tell
end run
