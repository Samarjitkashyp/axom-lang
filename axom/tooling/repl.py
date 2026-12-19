from __future__ import annotations

from typing import Callable

from axom import __version__
from axom.interpreter import AxomRuntimeError, Interpreter
from axom.lexer import Lexer, LexerError
from axom.parser import ParseError, Parser


def run_repl(input_fn: Callable[[str], str] = input, output_fn: Callable[[str], None] = print) -> int:
    """Run an interactive AXOM LANG REPL session."""
    interp = Interpreter(output_fn=output_fn)
    output_fn(f"AXOM LANG v{__version__} REPL (type 'exit' or 'niklo' to quit, 'madad' for help)")
    buf = ""
    while True:
        prompt = "axom> " if not buf else "....> "
        try:
            line = input_fn(prompt)
        except (EOFError, KeyboardInterrupt):
            output_fn("")
            break

        cmd = line.strip()
        if not buf and cmd in ("exit", "quit", "niklo"):
            break
        if not buf and cmd in ("help", "madad"):
            output_fn("Examples: pakdo x = 10 | kaam f(a) { bhejo a * 2 } | dikhao(ganit.sqrt(16)) | niklo")
            continue
        if not buf and not cmd:
            continue

        buf = (buf + "\n" + line) if buf else line
        if buf.count("{") > buf.count("}"):
            continue

        try:
            program = Parser(Lexer(buf).tokenize()).parse()
            interp.run(program)
        except (LexerError, ParseError, AxomRuntimeError) as err:
            output_fn(f"Error: {err}")
        buf = ""
    return 0
