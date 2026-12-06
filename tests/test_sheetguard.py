import csv
from io import StringIO
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

core = run_path(str(Path(__file__).resolve().parents[1] / "SheetGuard.pyw"))
read_table, csv_text, write_new_table = (core[name] for name in ("read_table", "csv_text", "write_new_table"))


class SheetGuardTests(unittest.TestCase):
    def test_handles_bom_quoted_delimiters_and_removes_unselected_columns(self):
        with TemporaryDirectory() as folder:
            source = Path(folder, "input.csv")
            source.write_bytes('Сумма;Почта;Проект\r\n50;"a;b@example.test";"А\nБ"\r\n'.encode("utf-8-sig"))
            rows = read_table(source, ";")
            result = csv_text(rows, (0, 2), ";")
            self.assertEqual(list(csv.reader(StringIO(result), delimiter=";")), [["Сумма", "Проект"], ["50", "А\nБ"]])
            self.assertNotIn("example.test", result)

    def test_marks_formula_like_cells_and_preserves_embedded_quotes(self):
        result = csv_text([["@title", "plain"], [" =1+1", 'a,"b"'], ["＠test", "ok"]], (0, 1), ",")
        self.assertEqual(
            list(csv.reader(StringIO(result))),
            [["'@title", "plain"], ["' =1+1", 'a,"b"'], ["'＠test", "ok"]],
        )

    def test_rejects_ragged_rows_and_empty_selection(self):
        with TemporaryDirectory() as folder:
            source = Path(folder, "input.csv")
            source.write_text("a,b\n1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_table(source, ",")
            with self.assertRaises(ValueError):
                csv_text([["a"]], (), ",")

    def test_does_not_overwrite_export(self):
        with TemporaryDirectory() as folder:
            target = Path(folder, "output.csv")
            write_new_table(target, "first")
            with self.assertRaises(FileExistsError):
                write_new_table(target, "second")
            self.assertEqual(target.read_text(encoding="utf-8-sig"), "first")
