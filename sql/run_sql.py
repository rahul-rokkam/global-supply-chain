"""Run a .sql file statement-by-statement on the demo warehouse (split on ';' outside $$ blocks)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_gen"))
from load import sql  # noqa: E402


def statements(text: str):
    buf, in_dollar = [], False
    for line in text.splitlines():
        if line.strip().startswith("--") and not in_dollar:
            continue
        if line.count("$$") % 2 == 1:
            in_dollar = not in_dollar
        buf.append(line)
        if not in_dollar and line.rstrip().endswith(";"):
            s = "\n".join(buf).strip().rstrip(";")
            if s:
                yield s
            buf = []


if __name__ == "__main__":
    for s in statements(Path(sys.argv[1]).read_text()):
        try:
            sql(s)
            print("ok  ", s.splitlines()[0][:100])
        except RuntimeError as e:
            msg = str(e).splitlines()[0]
            print("FAIL", s.splitlines()[0][:100], "->", msg[:200])
