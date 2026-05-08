#!/usr/bin/env python3
"""
MicroWorld BASIC Emulator - MicroBee Systems
Full syntax emulator for Linux terminal
Based on MicroWorld BASIC v5.x/6.x as used on the MicroBee computer (1982-1990)
Reference: http://mbee.compoutpost.com/ and https://microbee-mspp.org
"""

import sys
import re
import math
import random
import time
import os

class MicroWorldBASIC:
    def __init__(self):
        self.program = {}           # {line_num: statement_string}
        self.vars = {}              # numeric and string variables
        self.arrays = {}            # DIM arrays
        self.data_list = []         # DATA values
        self.data_ptr = 0           # READ pointer
        self.for_stack = []         # FOR/NEXT stack
        self.gosub_stack = []       # GOSUB/RETURN stack
        self.lines = []             # sorted line numbers
        self.pc = 0                 # program counter (index into self.lines)
        self.running = False
        self.screen_width = 64
        self.screen_height = 16
        self.cursor_x = 0
        self.cursor_y = 0
        self.lores_mode = True      # LORES vs HIRES
        self.colour = 7             # default colour (white)
        self.on_goto_table = {}
        self.fn_defs = {}           # DEF FN definitions

    # ─────────────────────────────────────────────
    # EXPRESSION EVALUATOR
    # ─────────────────────────────────────────────
    def eval_expr(self, expr):
        """Evaluate a numeric or string expression."""
        expr = expr.strip()
        if not expr:
            return 0

        # String literal
        if expr.startswith('"') and expr.endswith('"'):
            return expr[1:-1]

        # String variable
        if re.match(r'^[A-Z][A-Z0-9]*\$$', expr, re.I):
            return self.vars.get(expr.upper(), "")

        # Array element e.g. A(3) or A$(2)
        arr_match = re.match(r'^([A-Z][A-Z0-9]*\$?)\((.+)\)$', expr, re.I)
        if arr_match:
            name = arr_match.group(1).upper()
            idx = int(self.eval_expr(arr_match.group(2)))
            if name in self.arrays:
                arr = self.arrays[name]
                if 0 <= idx < len(arr):
                    return arr[idx]
            return 0

        # Built-in functions
        fn_match = re.match(r'^([A-Z]+\$?)\((.+)\)$', expr, re.I)
        if fn_match:
            fname = fn_match.group(1).upper()
            farg_str = fn_match.group(2)
            result = self._call_function(fname, farg_str)
            if result is not None:
                return result

        # User-defined DEF FN
        udf_match = re.match(r'^FN\s*([A-Z]+)\((.+)\)$', expr, re.I)
        if udf_match:
            fname = udf_match.group(1).upper()
            farg = self.eval_expr(udf_match.group(2))
            if fname in self.fn_defs:
                param, body = self.fn_defs[fname]
                old = self.vars.get(param)
                self.vars[param] = farg
                result = self.eval_expr(body)
                if old is None:
                    self.vars.pop(param, None)
                else:
                    self.vars[param] = old
                return result

        # Replace variables in expression for eval
        try:
            processed = self._substitute_vars(expr)
            result = eval(processed, {"__builtins__": None}, {
                "abs": abs, "int": int, "float": float,
                "round": round, "max": max, "min": min,
                "True": True, "False": False
            })
            return result
        except:
            return 0

    def _substitute_vars(self, expr):
        """Replace BASIC variable names with their Python values."""
        # Replace string vars first (longer names first to avoid partial matches)
        result = expr
        str_vars = {k: v for k, v in self.vars.items() if k.endswith('$')}
        num_vars = {k: v for k, v in self.vars.items() if not k.endswith('$')}

        for var in sorted(str_vars.keys(), key=len, reverse=True):
            val = str_vars[var]
            result = re.sub(rf'\b{re.escape(var)}\b', repr(val), result, flags=re.I)

        for var in sorted(num_vars.keys(), key=len, reverse=True):
            val = num_vars[var]
            result = re.sub(rf'\b{re.escape(var)}\b', str(val), result, flags=re.I)

        # Replace BASIC operators
        result = result.replace('<>', '!=').replace('AND', ' and ').replace('OR', ' or ').replace('NOT ', ' not ')
        return result

    def _split_args(self, arg_str):
        """Split comma-separated arguments respecting parentheses and strings."""
        args = []
        depth = 0
        current = ""
        in_str = False
        for ch in arg_str:
            if ch == '"':
                in_str = not in_str
                current += ch
            elif in_str:
                current += ch
            elif ch == '(':
                depth += 1
                current += ch
            elif ch == ')':
                depth -= 1
                current += ch
            elif ch == ',' and depth == 0:
                args.append(current.strip())
                current = ""
            else:
                current += ch
        if current.strip():
            args.append(current.strip())
        return args

    def _call_function(self, fname, farg_str):
        """Handle built-in BASIC functions."""
        args = self._split_args(farg_str)
        a = self.eval_expr(args[0]) if args else 0

        # Math functions
        if fname == 'ABS':    return abs(a)
        if fname == 'INT':    return int(a)
        if fname == 'SQR':    return math.sqrt(a) if a >= 0 else 0
        if fname == 'SIN':    return math.sin(a)
        if fname == 'COS':    return math.cos(a)
        if fname == 'TAN':    return math.tan(a)
        if fname == 'ATN':    return math.atan(a)
        if fname == 'EXP':    return math.exp(a)
        if fname == 'LOG':    return math.log(a) if a > 0 else 0
        if fname == 'SGN':    return (1 if a > 0 else -1 if a < 0 else 0)
        if fname == 'RND':
            if a == 0: return random.random()
            if a < 0: random.seed(int(a)); return random.random()
            return random.randint(1, int(a))
        if fname == 'FIX':    return int(a) if a >= 0 else -int(-a)
        if fname == 'CINT':   return round(a)
        if fname == 'CSNG':   return float(a)
        if fname == 'CDBL':   return float(a)

        # String functions
        if fname == 'LEN':    return len(str(a))
        if fname == 'ASC':    return ord(str(a)[0]) if str(a) else 0
        if fname == 'CHR$':   return chr(int(a))
        if fname == 'STR$':
            v = int(a) if a == int(a) else a
            return str(v)
        if fname == 'VAL':    
            try: return float(str(a))
            except: return 0
        if fname == 'LEFT$':
            s = str(a); n = int(self.eval_expr(args[1])) if len(args) > 1 else 1
            return s[:n]
        if fname == 'RIGHT$':
            s = str(a); n = int(self.eval_expr(args[1])) if len(args) > 1 else 1
            return s[-n:] if n else ""
        if fname == 'MID$':
            s = str(a)
            start = int(self.eval_expr(args[1])) - 1 if len(args) > 1 else 0
            length = int(self.eval_expr(args[2])) if len(args) > 2 else len(s)
            return s[start:start+length]
        if fname == 'INSTR':
            if len(args) == 2:
                haystack = str(self.eval_expr(args[0]))
                needle = str(self.eval_expr(args[1]))
                pos = haystack.find(needle)
                return pos + 1 if pos >= 0 else 0
            elif len(args) == 3:
                start = int(self.eval_expr(args[0])) - 1
                haystack = str(self.eval_expr(args[1]))
                needle = str(self.eval_expr(args[2]))
                pos = haystack.find(needle, start)
                return pos + 1 if pos >= 0 else 0
        if fname == 'STRING$':
            n = int(a); ch = self.eval_expr(args[1]) if len(args) > 1 else " "
            if isinstance(ch, (int, float)): ch = chr(int(ch))
            return str(ch)[0] * n
        if fname == 'SPACE$':  return ' ' * int(a)
        if fname == 'TAB':     return ' ' * int(a)  # simplified
        if fname == 'HEX$':    return hex(int(a))[2:].upper()
        if fname == 'OCT$':    return oct(int(a))[2:]
        if fname == 'BIN$':    return bin(int(a))[2:]

        # Type check
        if fname == 'PEEK':    return 0   # memory not emulated
        if fname == 'INP':     return 0   # port not emulated
        if fname == 'EOF':     return -1  # simplified

        # Screen/cursor
        if fname == 'POS':     return self.cursor_x
        if fname == 'VPOS':    return self.cursor_y

        return None

    # ─────────────────────────────────────────────
    # STATEMENT EXECUTOR
    # ─────────────────────────────────────────────
    def exec_stmt(self, stmt, line_num=None):
        """Execute a single BASIC statement. Returns jump target or None."""
        stmt = stmt.strip()
        if not stmt or stmt.startswith("REM") or stmt.startswith("'"):
            return None

        ucase = stmt.upper()

        # ── PRINT ──────────────────────────────────
        if ucase.startswith("PRINT") or ucase.startswith("?"):
            content = stmt[5:].strip() if ucase.startswith("PRINT") else stmt[1:].strip()
            self._do_print(content)
            return None

        # ── INPUT ──────────────────────────────────
        if ucase.startswith("INPUT"):
            content = stmt[5:].strip()
            prompt = ""
            if content.startswith('"'):
                end = content.index('"', 1)
                prompt = content[1:end]
                content = content[end+1:].lstrip(';').lstrip(',').strip()
            varnames = [v.strip() for v in content.split(',')]
            raw = input(prompt + "? ")
            vals = [v.strip() for v in raw.split(',')]
            for i, vn in enumerate(varnames):
                val = vals[i] if i < len(vals) else ""
                vn = vn.upper()
                if vn.endswith('$'):
                    self.vars[vn] = val
                else:
                    try: self.vars[vn] = float(val) if '.' in val else int(val)
                    except: self.vars[vn] = 0
            return None

        # ── LINE INPUT ─────────────────────────────
        if ucase.startswith("LINE INPUT"):
            content = stmt[10:].strip()
            prompt = ""
            if content.startswith('"'):
                end = content.index('"', 1)
                prompt = content[1:end]
                content = content[end+1:].lstrip(';').strip()
            vn = content.strip().upper()
            raw = input(prompt)
            self.vars[vn] = raw
            return None

        # ── LET / Assignment ───────────────────────
        if ucase.startswith("LET "):
            stmt = stmt[4:].strip()
            ucase = stmt.upper()

        # Array assignment e.g. A(I) = expr
        arr_assign = re.match(r'^([A-Z][A-Z0-9]*\$?)\((.+?)\)\s*=\s*(.+)$', stmt, re.I)
        if arr_assign:
            name = arr_assign.group(1).upper()
            idx = int(self.eval_expr(arr_assign.group(2)))
            val = self.eval_expr(arr_assign.group(3))
            if name not in self.arrays:
                self.arrays[name] = [0] * 11
            while idx >= len(self.arrays[name]):
                self.arrays[name].append(0)
            self.arrays[name][idx] = val
            return None

        # Simple assignment
        assign = re.match(r'^([A-Z][A-Z0-9]*\$?)\s*=\s*(.+)$', stmt, re.I)
        if assign:
            vn = assign.group(1).upper()
            val = self.eval_expr(assign.group(2))
            self.vars[vn] = val
            return None

        # ── GOTO ───────────────────────────────────
        if ucase.startswith("GOTO") or ucase.startswith("GO TO"):
            target = int(re.search(r'\d+', stmt).group())
            return ('goto', target)

        # ── GOSUB ──────────────────────────────────
        if ucase.startswith("GOSUB") or ucase.startswith("GO SUB"):
            target = int(re.search(r'\d+', stmt).group())
            return ('gosub', target)

        # ── RETURN ─────────────────────────────────
        if ucase.startswith("RETURN"):
            return ('return',)

        # ── ON GOTO / ON GOSUB ─────────────────────
        on_match = re.match(r'^ON\s+(.+?)\s+(GOTO|GOSUB)\s+(.+)$', stmt, re.I)
        if on_match:
            idx = int(self.eval_expr(on_match.group(1)))
            cmd = on_match.group(2).upper()
            targets = [int(t.strip()) for t in on_match.group(3).split(',')]
            if 1 <= idx <= len(targets):
                t = targets[idx - 1]
                return ('goto', t) if cmd == 'GOTO' else ('gosub', t)
            return None

        # ── IF / THEN / ELSE ───────────────────────
        if ucase.startswith("IF"):
            return self._do_if(stmt)

        # ── FOR ────────────────────────────────────
        if ucase.startswith("FOR"):
            m = re.match(r'^FOR\s+([A-Z][A-Z0-9]*)\s*=\s*(.+?)\s+TO\s+(.+?)(?:\s+STEP\s+(.+))?$', stmt, re.I)
            if m:
                var = m.group(1).upper()
                start = self.eval_expr(m.group(2))
                end = self.eval_expr(m.group(3))
                step = self.eval_expr(m.group(4)) if m.group(4) else 1
                self.vars[var] = start
                self.for_stack.append({'var': var, 'end': end, 'step': step, 'pc': self.pc})
            return None

        # ── NEXT ───────────────────────────────────
        if ucase.startswith("NEXT"):
            var = stmt[4:].strip().upper() or (self.for_stack[-1]['var'] if self.for_stack else None)
            if self.for_stack:
                frame = self.for_stack[-1]
                if not var or var == frame['var']:
                    self.vars[frame['var']] += frame['step']
                    if (frame['step'] > 0 and self.vars[frame['var']] <= frame['end']) or \
                       (frame['step'] < 0 and self.vars[frame['var']] >= frame['end']):
                        return ('goto_pc', frame['pc'])
                    else:
                        self.for_stack.pop()
            return None

        # ── WHILE / WEND ───────────────────────────
        if ucase.startswith("WHILE"):
            cond = stmt[5:].strip()
            if self.eval_expr(cond):
                self.for_stack.append({'type': 'while', 'cond': cond, 'pc': self.pc})
            else:
                # Skip to WEND
                return ('skip_wend',)
            return None

        if ucase.startswith("WEND"):
            if self.for_stack and self.for_stack[-1].get('type') == 'while':
                frame = self.for_stack[-1]
                if self.eval_expr(frame['cond']):
                    return ('goto_pc', frame['pc'])
                else:
                    self.for_stack.pop()
            return None

        # ── DIM ────────────────────────────────────
        if ucase.startswith("DIM"):
            content = stmt[3:].strip()
            for decl in content.split(','):
                decl = decl.strip()
                m = re.match(r'([A-Z][A-Z0-9]*\$?)\((\d+)\)', decl, re.I)
                if m:
                    name = m.group(1).upper()
                    size = int(m.group(2)) + 1
                    default = "" if name.endswith('$') else 0
                    self.arrays[name] = [default] * size
            return None

        # ── DATA ───────────────────────────────────
        if ucase.startswith("DATA"):
            # DATA is pre-scanned; skip at runtime
            return None

        # ── READ ───────────────────────────────────
        if ucase.startswith("READ"):
            varnames = [v.strip().upper() for v in stmt[4:].strip().split(',')]
            for vn in varnames:
                if self.data_ptr < len(self.data_list):
                    val = self.data_list[self.data_ptr]
                    self.data_ptr += 1
                    if vn.endswith('$'):
                        self.vars[vn] = str(val)
                    else:
                        try: self.vars[vn] = float(val) if '.' in str(val) else int(val)
                        except: self.vars[vn] = 0
                else:
                    print("?OUT OF DATA ERROR")
            return None

        # ── RESTORE ────────────────────────────────
        if ucase.startswith("RESTORE"):
            self.data_ptr = 0
            return None

        # ── END / STOP ─────────────────────────────
        if ucase in ('END', 'STOP'):
            return ('end',)

        # ── CLS ────────────────────────────────────
        if ucase.startswith("CLS"):
            print("\x1b[2J\x1b[H", end="")
            self.cursor_x = 0; self.cursor_y = 0
            return None

        # ── LOCATE / AT ────────────────────────────
        if ucase.startswith("LOCATE") or ucase.startswith("AT"):
            kw = "LOCATE" if ucase.startswith("LOCATE") else "AT"
            args = stmt[len(kw):].strip()
            parts = [p.strip() for p in args.split(',')]
            if len(parts) >= 2:
                row = int(self.eval_expr(parts[0]))
                col = int(self.eval_expr(parts[1]))
                print(f"\x1b[{row};{col}H", end="")
                self.cursor_x = col; self.cursor_y = row
            return None

        # ── SOUND ──────────────────────────────────
        if ucase.startswith("SOUND"):
            args = stmt[5:].strip().split(',')
            # Simulate with terminal bell
            print('\a', end='', flush=True)
            return None

        # ── BEEP ───────────────────────────────────
        if ucase.startswith("BEEP"):
            print('\a', end='', flush=True)
            return None

        # ── COLOUR / COLOR ─────────────────────────
        if ucase.startswith("COLOUR") or ucase.startswith("COLOR"):
            kw = "COLOUR" if ucase.startswith("COLOUR") else "COLOR"
            args = stmt[len(kw):].strip().split(',')
            fg = int(self.eval_expr(args[0])) if args else 7
            bg = int(self.eval_expr(args[1])) if len(args) > 1 else 0
            # Map to ANSI colours (simplified)
            ansi_map = {0:30,1:34,2:32,3:36,4:31,5:35,6:33,7:37}
            fg_code = ansi_map.get(fg % 8, 37)
            bg_code = ansi_map.get(bg % 8, 30) + 10
            print(f"\x1b[{fg_code};{bg_code}m", end="")
            self.colour = fg
            return None

        # ── INVERSE / NORMAL ───────────────────────
        if ucase.startswith("INVERSE"):
            print("\x1b[7m", end="")
            return None
        if ucase.startswith("NORMAL"):
            print("\x1b[0m", end="")
            return None

        # ── HIRES / LORES ──────────────────────────
        if ucase.startswith("HIRES"):
            self.lores_mode = False
            print("[HIRES MODE]")
            return None
        if ucase.startswith("LORES"):
            self.lores_mode = True
            print("[LORES MODE]")
            return None

        # ── SET / RESET / INVERT (pixel ops) ───────
        if ucase.startswith("SET") or ucase.startswith("RESET") or ucase.startswith("INVERT"):
            # Pixel operations - simulated as text markers
            m = re.match(r'^(SET|RESET|INVERT)\s*\((.+?),(.+?)\)', stmt, re.I)
            if m:
                cmd = m.group(1).upper()
                x = int(self.eval_expr(m.group(2)))
                y = int(self.eval_expr(m.group(3)))
                sym = {'SET': '*', 'RESET': ' ', 'INVERT': '#'}[cmd]
                print(f"\x1b[{y};{x}H{sym}", end="", flush=True)
            return None

        # ── PLOT ───────────────────────────────────
        if ucase.startswith("PLOT"):
            m = re.match(r'^PLOT\s*(.+?),(.+?)(?:,(.+))?$', stmt, re.I)
            if m:
                x = int(self.eval_expr(m.group(1)))
                y = int(self.eval_expr(m.group(2)))
                print(f"\x1b[{y};{x}H*", end="", flush=True)
            return None

        # ── POKE ───────────────────────────────────
        if ucase.startswith("POKE"):
            # Memory not emulated; silently ignore
            return None

        # ── OUT ────────────────────────────────────
        if ucase.startswith("OUT"):
            # Port I/O not emulated; silently ignore
            return None

        # ── WAIT ───────────────────────────────────
        if ucase.startswith("WAIT"):
            args = stmt[4:].strip().split(',')
            try: time.sleep(float(self.eval_expr(args[0])) / 1000)
            except: pass
            return None

        # ── SLEEP ──────────────────────────────────
        if ucase.startswith("SLEEP"):
            try: time.sleep(float(self.eval_expr(stmt[5:].strip())))
            except: pass
            return None

        # ── DEF FN ─────────────────────────────────
        if ucase.startswith("DEF FN"):
            m = re.match(r'^DEF\s+FN\s*([A-Z]+)\s*\(([A-Z]+)\)\s*=\s*(.+)$', stmt, re.I)
            if m:
                self.fn_defs[m.group(1).upper()] = (m.group(2).upper(), m.group(3))
            return None

        # ── SWAP ───────────────────────────────────
        if ucase.startswith("SWAP"):
            m = re.match(r'^SWAP\s+([A-Z][A-Z0-9]*\$?)\s*,\s*([A-Z][A-Z0-9]*\$?)$', stmt, re.I)
            if m:
                a, b = m.group(1).upper(), m.group(2).upper()
                self.vars[a], self.vars[b] = self.vars.get(b, 0), self.vars.get(a, 0)
            return None

        # ── RANDOMIZE ──────────────────────────────
        if ucase.startswith("RANDOMIZE"):
            seed = stmt[9:].strip()
            if seed:
                random.seed(int(self.eval_expr(seed)))
            else:
                random.seed()
            return None

        # ── CSAVE / CLOAD / SAVE / LOAD ────────────
        if ucase.startswith("CSAVE") or ucase.startswith("SAVE"):
            kw = "CSAVE" if ucase.startswith("CSAVE") else "SAVE"
            fname = stmt[len(kw):].strip().strip('"')
            if not fname.endswith('.mwb'):
                fname += '.mwb'
            with open(fname, 'w') as f:
                for ln in sorted(self.program.keys()):
                    f.write(f"{ln} {self.program[ln]}\n")
            print(f"SAVING {fname.upper()}")
            return None

        if ucase.startswith("CLOAD") or ucase.startswith("LOAD"):
            kw = "CLOAD" if ucase.startswith("CLOAD") else "LOAD"
            fname = stmt[len(kw):].strip().strip('"')
            if not fname.endswith('.mwb'):
                fname += '.mwb'
            try:
                self.program = {}
                with open(fname, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            parts = line.split(None, 1)
                            if parts[0].isdigit():
                                self.program[int(parts[0])] = parts[1] if len(parts) > 1 else ""
                print(f"LOADING {fname.upper()}")
            except FileNotFoundError:
                print(f"?FILE NOT FOUND: {fname.upper()}")
            return None

        # ── DIR ────────────────────────────────────
        if ucase.startswith("DIR"):
            files = [f for f in os.listdir('.') if f.endswith('.mwb')]
            if files:
                for f in files: print(f.upper())
            else:
                print("NO FILES")
            return None

        # ── KILL ───────────────────────────────────
        if ucase.startswith("KILL"):
            fname = stmt[4:].strip().strip('"')
            try:
                os.remove(fname)
                print(f"KILLED {fname.upper()}")
            except:
                print("?FILE NOT FOUND")
            return None

        # ── NAME (rename) ──────────────────────────
        if ucase.startswith("NAME"):
            m = re.match(r'^NAME\s+"?(.+?)"?\s+AS\s+"?(.+?)"?$', stmt, re.I)
            if m:
                try:
                    os.rename(m.group(1), m.group(2))
                    print(f"RENAMED")
                except:
                    print("?ERROR")
            return None

        # ── SYSTEM ─────────────────────────────────
        if ucase.startswith("SYSTEM"):
            print("RETURNING TO SYSTEM")
            return ('end',)

        # ── PAK / MEM / NET ────────────────────────
        if ucase.startswith("PAK") or ucase.startswith("MEM") or ucase.startswith("NET"):
            print("?FEATURE NOT AVAILABLE IN EMULATION")
            return None

        # ── MENU ───────────────────────────────────
        if ucase.startswith("MENU"):
            print("MICROWORLD BASIC MENU")
            print("1. RUN PROGRAM")
            print("2. LIST PROGRAM")
            print("3. NEW PROGRAM")
            print("4. EXIT")
            return None

        # ── LISTU / LISTL ──────────────────────────
        if ucase.startswith("LISTU"):
            for ln in sorted(self.program.keys()):
                print(f"{ln} {self.program[ln].upper()}")
            return None
        if ucase.startswith("LISTL"):
            for ln in sorted(self.program.keys()):
                print(f"{ln} {self.program[ln].lower()}")
            return None

        # ── OPEN / CLOSE (file I/O stubs) ──────────
        if ucase.startswith("OPEN") or ucase.startswith("CLOSE"):
            print("?FILE I/O NOT FULLY EMULATED")
            return None

        # ── PRINT USING ────────────────────────────
        if ucase.startswith("PRINT USING"):
            content = stmt[11:].strip()
            # Simplified: just print the value
            parts = content.split(';')
            fmt = parts[0].strip().strip('"') if parts else ""
            val = self.eval_expr(parts[1].strip()) if len(parts) > 1 else ""
            try:
                print(fmt % val)
            except:
                print(val)
            return None

        # ── WRITE ──────────────────────────────────
        if ucase.startswith("WRITE"):
            content = stmt[5:].strip()
            parts = [p.strip() for p in content.split(',')]
            out = []
            for p in parts:
                v = self.eval_expr(p)
                out.append(f'"{v}"' if isinstance(v, str) else str(v))
            print(','.join(out))
            return None

        # ── UNKNOWN ────────────────────────────────
        print(f"?SYNTAX ERROR IN {line_num or '?'}: {stmt[:40]}")
        return None

    def _do_print(self, content):
        """Handle PRINT statement with semicolons, commas, TAB."""
        if not content:
            print()
            return

        parts = re.split(r'(;|,)', content)
        output = ""
        suppress_newline = False

        for i, part in enumerate(parts):
            part = part.strip()
            if part == ';':
                suppress_newline = True
                continue
            elif part == ',':
                # Tab to next 14-char column
                col = (len(output) // 14 + 1) * 14
                output += ' ' * (col - len(output))
                suppress_newline = True
                continue
            elif not part:
                continue

            val = self.eval_expr(part)
            if isinstance(val, float) and val == int(val):
                val = int(val)
            output += str(val)
            suppress_newline = False

        if suppress_newline:
            print(output, end='', flush=True)
        else:
            print(output)

    def _do_if(self, stmt):
        """Handle IF/THEN/ELSE."""
        # Match IF ... THEN ... [ELSE ...]
        m = re.match(r'^IF\s+(.+?)\s+THEN\s+(.+?)(?:\s+ELSE\s+(.+))?$', stmt, re.I)
        if not m:
            return None

        cond_str = m.group(1)
        then_part = m.group(2).strip()
        else_part = m.group(3).strip() if m.group(3) else None

        cond = self.eval_expr(cond_str)

        if cond:
            if then_part.isdigit():
                return ('goto', int(then_part))
            else:
                return self.exec_stmt(then_part)
        else:
            if else_part:
                if else_part.isdigit():
                    return ('goto', int(else_part))
                else:
                    return self.exec_stmt(else_part)
        return None

    # ─────────────────────────────────────────────
    # PROGRAM RUNNER
    # ─────────────────────────────────────────────
    def _prescan_data(self):
        """Pre-scan program for DATA statements."""
        self.data_list = []
        self.data_ptr = 0
        for ln in sorted(self.program.keys()):
            stmt = self.program[ln].strip()
            if stmt.upper().startswith("DATA"):
                raw = stmt[4:].strip()
                for item in raw.split(','):
                    self.data_list.append(item.strip().strip('"'))

    def run(self):
        self.vars = {}
        self.arrays = {}
        self.for_stack = []
        self.gosub_stack = []
        self.lines = sorted(self.program.keys())
        self.pc = 0
        self.running = True
        self._prescan_data()

        try:
            while self.running and self.pc < len(self.lines):
                line_num = self.lines[self.pc]
                raw_stmt = self.program[line_num].strip()

                # Handle multiple statements on one line (colon separator)
                stmts = self._split_stmts(raw_stmt)
                jumped = False

                for stmt in stmts:
                    result = self.exec_stmt(stmt, line_num)

                    if result is None:
                        continue
                    elif result[0] == 'end':
                        self.running = False
                        break
                    elif result[0] == 'goto':
                        target = result[1]
                        if target in self.lines:
                            self.pc = self.lines.index(target)
                        else:
                            print(f"?UNDEFINED LINE {target}")
                            self.running = False
                        jumped = True
                        break
                    elif result[0] == 'goto_pc':
                        self.pc = result[1]
                        jumped = True
                        break
                    elif result[0] == 'gosub':
                        target = result[1]
                        if target in self.lines:
                            self.gosub_stack.append(self.pc + 1)
                            self.pc = self.lines.index(target)
                        else:
                            print(f"?UNDEFINED LINE {target}")
                            self.running = False
                        jumped = True
                        break
                    elif result[0] == 'return':
                        if self.gosub_stack:
                            self.pc = self.gosub_stack.pop()
                        else:
                            print("?RETURN WITHOUT GOSUB")
                            self.running = False
                        jumped = True
                        break
                    elif result[0] == 'skip_wend':
                        # Find matching WEND
                        depth = 1
                        self.pc += 1
                        while self.pc < len(self.lines):
                            s = self.program[self.lines[self.pc]].strip().upper()
                            if s.startswith("WHILE"): depth += 1
                            if s.startswith("WEND"): depth -= 1
                            if depth == 0: break
                            self.pc += 1
                        jumped = True
                        break

                if not jumped:
                    self.pc += 1

        except KeyboardInterrupt:
            print("\nBREAK")
        except Exception as e:
            print(f"?ERROR IN {self.lines[self.pc] if self.pc < len(self.lines) else '?'}: {e}")

        self.running = False
        print("\nREADY")

    def _split_stmts(self, line):
        """Split a line by colon, but not inside strings."""
        stmts = []
        current = ""
        in_str = False
        for ch in line:
            if ch == '"':
                in_str = not in_str
                current += ch
            elif ch == ':' and not in_str:
                stmts.append(current.strip())
                current = ""
            else:
                current += ch
        if current.strip():
            stmts.append(current.strip())
        return stmts

    # ─────────────────────────────────────────────
    # DIRECT COMMANDS
    # ─────────────────────────────────────────────
    def cmd_list(self, args=""):
        args = args.strip()
        if '-' in args:
            parts = args.split('-')
            lo = int(parts[0]) if parts[0].strip() else 0
            hi = int(parts[1]) if parts[1].strip() else 999999
        elif args.isdigit():
            lo = hi = int(args)
        else:
            lo, hi = 0, 999999
        for ln in sorted(self.program.keys()):
            if lo <= ln <= hi:
                print(f"{ln} {self.program[ln]}")

    def cmd_new(self):
        self.program = {}
        self.vars = {}
        self.arrays = {}
        self.data_list = []
        self.data_ptr = 0
        self.for_stack = []
        self.gosub_stack = []

    def cmd_renum(self, args=""):
        """Renumber program lines."""
        start = 10
        step = 10
        parts = args.strip().split(',')
        if parts[0].strip().isdigit(): start = int(parts[0])
        if len(parts) > 1 and parts[1].strip().isdigit(): step = int(parts[1])

        old_lines = sorted(self.program.keys())
        mapping = {old: start + i * step for i, old in enumerate(old_lines)}
        new_prog = {}
        for old, new in mapping.items():
            stmt = self.program[old]
            # Update GOTO/GOSUB targets
            def replace_target(m):
                kw = m.group(1)
                targets = m.group(2).split(',')
                new_targets = []
                for t in targets:
                    t = t.strip()
                    if t.isdigit() and int(t) in mapping:
                        new_targets.append(str(mapping[int(t)]))
                    else:
                        new_targets.append(t)
                return kw + ' ' + ','.join(new_targets)
            stmt = re.sub(r'(GOTO|GOSUB|THEN|ELSE)\s+([\d,\s]+)', replace_target, stmt, flags=re.I)
            new_prog[new] = stmt
        self.program = new_prog
        print("OK")

    def cmd_vars(self):
        """Show all variables."""
        if not self.vars:
            print("NO VARIABLES")
            return
        for k, v in sorted(self.vars.items()):
            print(f"  {k} = {repr(v)}")

    def cmd_free(self):
        """Show free memory (simulated)."""
        used = sum(len(v) for v in self.program.values())
        free = 32768 - used
        print(f"{free} BYTES FREE")

    def cmd_help(self):
        print("""
MICROWORLD BASIC - COMMAND REFERENCE
=====================================
PROGRAM CONTROL:
  RUN          - Run the program
  LIST [n[-m]] - List program (optional range)
  NEW          - Clear program and variables
  RENUM [s,i]  - Renumber lines (start, increment)
  VARS         - Show all variables
  FREE         - Show free memory

STATEMENTS:
  PRINT / ?    - Print to screen
  INPUT        - Get user input
  LINE INPUT   - Get full line input
  LET          - Assign variable (optional)
  IF/THEN/ELSE - Conditional
  FOR/TO/STEP  - Loop start
  NEXT         - Loop end
  WHILE/WEND   - While loop
  GOTO         - Jump to line
  GOSUB/RETURN - Subroutine call/return
  ON x GOTO/GOSUB - Computed jump
  DATA/READ/RESTORE - Data handling
  DIM          - Declare array
  DEF FN       - Define function
  REM / '      - Comment
  END / STOP   - End program
  SWAP         - Swap two variables

I/O & DISPLAY:
  CLS          - Clear screen
  LOCATE r,c   - Position cursor
  COLOUR fg,bg - Set colour (0-7)
  INVERSE      - Reverse video
  NORMAL       - Normal video
  SOUND f,d    - Play sound (simulated)
  BEEP         - Bell

GRAPHICS:
  HIRES        - High resolution mode
  LORES        - Low resolution mode
  SET(x,y)     - Set pixel
  RESET(x,y)   - Clear pixel
  INVERT(x,y)  - Invert pixel
  PLOT x,y     - Plot point

FILE I/O:
  SAVE "name"  - Save program to disk
  LOAD "name"  - Load program from disk
  CSAVE "name" - Save to tape (disk in emulator)
  CLOAD "name" - Load from tape (disk in emulator)
  DIR          - List .mwb files
  KILL "name"  - Delete file
  NAME "a" AS "b" - Rename file

FUNCTIONS:
  ABS, INT, SQR, SIN, COS, TAN, ATN, EXP, LOG
  SGN, RND, FIX, CINT, CSNG, CDBL
  LEN, ASC, CHR$, STR$, VAL
  LEFT$, RIGHT$, MID$, INSTR, STRING$, SPACE$
  HEX$, OCT$, BIN$, POS, VPOS
""")

    # ─────────────────────────────────────────────
    # MAIN LOOP
    # ─────────────────────────────────────────────
    def main_loop(self):
        print("\x1b[2J\x1b[H", end="")  # Clear screen
        print("MICROWORLD BASIC V5.29E")
        print("APPLIED TECHNOLOGY - MICROBEE SYSTEMS")
        print("32767 BYTES FREE")
        print("COLD START\n")
        print("READY")

        while True:
            try:
                raw = input("> ").strip()
                if not raw:
                    continue

                uraw = raw.upper()

                # Direct commands (no line number)
                if uraw == "RUN":
                    self.run()
                elif uraw.startswith("LIST"):
                    self.cmd_list(raw[4:])
                elif uraw.startswith("LISTU"):
                    for ln in sorted(self.program.keys()):
                        print(f"{ln} {self.program[ln].upper()}")
                elif uraw.startswith("LISTL"):
                    for ln in sorted(self.program.keys()):
                        print(f"{ln} {self.program[ln].lower()}")
                elif uraw == "NEW":
                    self.cmd_new()
                    print("OK")
                elif uraw.startswith("RENUM"):
                    self.cmd_renum(raw[5:])
                elif uraw == "VARS":
                    self.cmd_vars()
                elif uraw == "FREE":
                    self.cmd_free()
                elif uraw == "HELP" or uraw == "?":
                    self.cmd_help()
                elif uraw == "CLS":
                    print("\x1b[2J\x1b[H", end="")
                elif uraw.startswith("SAVE") or uraw.startswith("CSAVE"):
                    self.exec_stmt(raw)
                elif uraw.startswith("LOAD") or uraw.startswith("CLOAD"):
                    self.exec_stmt(raw)
                elif uraw == "DIR":
                    self.exec_stmt("DIR")
                elif uraw.startswith("KILL"):
                    self.exec_stmt(raw)
                elif uraw == "EXIT" or uraw == "BYE" or uraw == "QUIT":
                    print("BYE")
                    break

                # Immediate execution (no line number, known statement)
                elif not raw[0].isdigit() and any(uraw.startswith(k) for k in [
                    "PRINT","?","INPUT","LET","IF","FOR","NEXT","WHILE","WEND",
                    "GOTO","GOSUB","RETURN","DATA","READ","RESTORE","DIM","DEF",
                    "SWAP","RANDOMIZE","SOUND","BEEP","COLOUR","COLOR","INVERSE",
                    "NORMAL","HIRES","LORES","SET","RESET","INVERT","PLOT","LOCATE",
                    "AT","POKE","OUT","WAIT","SLEEP","WRITE","SYSTEM","MENU"
                ]):
                    self.exec_stmt(raw)

                # Line entry (starts with digit)
                elif raw[0].isdigit():
                    parts = raw.split(None, 1)
                    ln = int(parts[0])
                    if len(parts) > 1:
                        self.program[ln] = parts[1]
                    else:
                        self.program.pop(ln, None)  # Delete line

                else:
                    print("?SYNTAX ERROR")

            except KeyboardInterrupt:
                print("\nBREAK")
            except EOFError:
                print("\nBYE")
                break
            except Exception as e:
                print(f"?ERROR: {e}")

if __name__ == "__main__":
    MicroWorldBASIC().main_loop()
