# 🐝MicroBee® Terminal

MicroWorld BASIC interpreter for the modern Linux terminal — a faithful emulation of the MicroBee computer's resident BASIC (1982–1990).

`microbee-terminal` boots straight into the unmistakable `MICROWORLD BASIC V5.29E` banner, drops you at a `>` prompt with `32767 BYTES FREE`, and lets you type line-numbered BASIC programs, `RUN` them, `LIST` them, `SAVE` them to `.mwb` files, and `CLOAD` them back — exactly as you would have done on an Applied Technology MicroBee in 1984. Full structured statements, eight-colour text, lo-res / hi-res pixel ops, sound (via the terminal bell), and the entire MicroWorld function library are all present.

## Features

- Authentic MicroWorld BASIC V5.29E cold-start banner and `READY` prompt.
- Line-numbered program editor with `LIST`, `LISTU`, `LISTL`, `RENUM`, `NEW`, and per-line edit/delete by re-entry.
- Full structured BASIC: `IF/THEN/ELSE`, `FOR/NEXT/STEP`, `WHILE/WEND`, `GOSUB/RETURN`, `ON…GOTO`, `ON…GOSUB`, `DEF FN`.
- Both numeric and string variables, multi-dimensional `DIM` arrays, `DATA`/`READ`/`RESTORE`.
- Complete math + string function library (`SIN`, `COS`, `RND`, `LEFT$`, `MID$`, `INSTR`, `CHR$`, `HEX$`, …).
- Eight-colour text via `COLOUR` / `INVERSE` / `NORMAL` mapped to ANSI escapes.
- `LORES` / `HIRES` mode switching with `SET`, `RESET`, `INVERT`, `PLOT` pixel operations.
- `SOUND` and `BEEP` driven through the terminal bell.
- File I/O for `.mwb` source files: `SAVE`, `LOAD`, `CSAVE`, `CLOAD`, `DIR`, `KILL`, `NAME … AS`.
- Direct (immediate-mode) execution of any statement entered without a line number.
- `VARS` and `FREE` debugging commands.
- Pure Python 3 — no third-party dependencies.

## Supported statements

| Category          | Statements                                                                     |
|-------------------|--------------------------------------------------------------------------------|
| Program control   | `RUN`, `LIST`, `LISTU`, `LISTL`, `NEW`, `RENUM`, `END`, `STOP`, `SYSTEM`       |
| Variables / data  | `LET`, `DIM`, `DATA`, `READ`, `RESTORE`, `SWAP`, `RANDOMIZE`, `DEF FN`         |
| Flow              | `IF/THEN/ELSE`, `FOR/TO/STEP`, `NEXT`, `WHILE/WEND`, `GOTO`, `GOSUB/RETURN`, `ON…GOTO`, `ON…GOSUB` |
| I/O & display     | `PRINT` (`?`), `PRINT USING`, `WRITE`, `INPUT`, `LINE INPUT`, `CLS`, `LOCATE` (`AT`), `COLOUR`/`COLOR`, `INVERSE`, `NORMAL` |
| Sound             | `SOUND`, `BEEP`                                                                |
| Graphics          | `LORES`, `HIRES`, `SET(x,y)`, `RESET(x,y)`, `INVERT(x,y)`, `PLOT x,y`          |
| Timing            | `WAIT`, `SLEEP`                                                                |
| Files             | `SAVE`, `LOAD`, `CSAVE`, `CLOAD`, `DIR`, `KILL`, `NAME … AS`                   |
| Comments          | `REM`, `'`                                                                     |

## Requirements

- Python 3.8+
- A terminal that understands ANSI escape sequences (any modern Linux terminal will do).

## Installation

```bash
git clone https://github.com/fpucore/microbee-terminal.git
cd microbee-terminal
chmod +x microbee.py

# Optional: put it on your PATH
mkdir -p ~/.local/bin
ln -s "$PWD/microbee.py" ~/.local/bin/microbee
```

## Usage

Launch the emulator:

```bash
python3 microbee.py
```

…or, if you symlinked it onto your `PATH`:

```bash
microbee
```

### Example session

```
MICROWORLD BASIC V5.29E
APPLIED TECHNOLOGY - MICROBEE SYSTEMS
32767 BYTES FREE
COLD START

READY
> 10 REM HELLO MICROBEE
> 20 FOR I = 1 TO 5
> 30   PRINT "HELLO, WORLD! "; I
> 40 NEXT I
> 50 END
> LIST
10 REM HELLO MICROBEE
20 FOR I = 1 TO 5
30   PRINT "HELLO, WORLD! "; I
40 NEXT I
50 END
> RUN
HELLO, WORLD! 1
HELLO, WORLD! 2
HELLO, WORLD! 3
HELLO, WORLD! 4
HELLO, WORLD! 5

READY
> SAVE "HELLO"
SAVING HELLO.MWB
> NEW
OK
> CLOAD "HELLO"
LOADING HELLO.MWB
> BYE
BYE
```

## Commands

Direct (immediate-mode) commands available at the `>` prompt:

| Command            | Purpose                                          |
|--------------------|--------------------------------------------------|
| `RUN`              | Execute the program currently in memory          |
| `LIST [n[-m]]`     | List the program (optional line range)           |
| `LISTU` / `LISTL`  | List in upper- or lower-case                     |
| `NEW`              | Erase program and all variables                  |
| `RENUM [s,i]`      | Renumber lines (start, increment; default 10,10) |
| `VARS`             | Show all current variable values                 |
| `FREE`             | Show simulated free memory                       |
| `CLS`              | Clear the screen                                 |
| `SAVE "name"`      | Save program to `name.mwb`                       |
| `LOAD "name"`      | Load program from `name.mwb`                     |
| `DIR`              | List `.mwb` files in the current directory       |
| `KILL "name"`      | Delete a file                                    |
| `NAME "a" AS "b"`  | Rename a file                                    |
| `HELP` / `?`       | Show command reference                           |
| `EXIT` / `BYE` / `QUIT` | Leave the emulator                          |

Any line entered with a leading number is stored in the program. Any other recognised statement (`PRINT`, `LET`, `FOR`, `IF`, `SET`, `PLOT`, …) is executed immediately.

Aliases: `PRINT` ≡ `?`, `SAVE` ≡ `CSAVE`, `LOAD` ≡ `CLOAD`, `COLOUR` ≡ `COLOR`, `LOCATE` ≡ `AT`, `EXIT` ≡ `BYE` ≡ `QUIT`.

## Functions

Built-in functions recognised by the expression evaluator:

- **Numeric:** `ABS`, `INT`, `FIX`, `SQR`, `SIN`, `COS`, `TAN`, `ATN`, `EXP`, `LOG`, `SGN`, `RND`, `CINT`, `CSNG`, `CDBL`
- **String:** `LEN`, `ASC`, `CHR$`, `STR$`, `VAL`, `LEFT$`, `RIGHT$`, `MID$`, `INSTR`, `STRING$`, `SPACE$`, `TAB`
- **Bases:** `HEX$`, `OCT$`, `BIN$`
- **Screen:** `POS`, `VPOS`
- **User-defined:** `DEF FN <name>(<param>) = <expr>` then `FN <name>(<arg>)`

`PEEK`, `INP`, and `EOF` are recognised but return constant stubs — the MicroBee's memory map and ports are not emulated.

## File format

Programs are saved as plain-text `.mwb` files: one BASIC line per text line, in the form

```
<line-number><space><statement>
```

For example:

```
10 REM HELLO MICROBEE
20 FOR I = 1 TO 5
30   PRINT "HELLO, WORLD! "; I
40 NEXT I
50 END
```

This means `.mwb` files are human-readable, diff-friendly, and can be edited with any text editor before being `CLOAD`-ed back into the emulator.

## License

Released under the [MIT License](LICENSE).

## Author

Chris McGimpsey-Jones (2026)

chrisjones.unixmen@gmail.com
